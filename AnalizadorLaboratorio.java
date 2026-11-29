import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public class AnalizadorLaboratorio {

    static class Registro {
        int id;
        String estacion;
        String turno;
        Double cargaCpu;
        Double temperatura;
        Double consumoKwh;
        Double horasUso;

        double cargaLimpia;
        double tempLimpia;
        double consumoLimpio;
        double tempZScore;
        double consumoZScore;
        double tempMinMax;
        double consumoMinMax;
        boolean esOutlierTemp;
        boolean esOutlierConsumo;

        int cluster;
        String nombreSegmento;
    }

    static class Stats {
        double media, mediana, std, min, max, rango, q1, q3, iqr, limInf, limSup;
    }

    public static void main(String[] args) throws Exception {
        List<Registro> registros = leerCSV("laboratorio_datos.csv");

        List<Double> cargasRaw = extraerNoNulos(registros, "carga");
        List<Double> tempsRaw = extraerNoNulos(registros, "temp");
        List<Double> consumosRaw = extraerNoNulos(registros, "consumo");

        Stats stCargaRaw = calcularStats(cargasRaw);
        Stats stTempRaw = calcularStats(tempsRaw);
        Stats stConsumoRaw = calcularStats(consumosRaw);

        for (Registro r : registros) {
            double cImp = (r.cargaCpu != null) ? r.cargaCpu : stCargaRaw.mediana;
            double tImp = (r.temperatura != null) ? r.temperatura : stTempRaw.mediana;
            double kImp = (r.consumoKwh != null) ? r.consumoKwh : stConsumoRaw.mediana;

            r.esOutlierTemp = (tImp < stTempRaw.limInf || tImp > stTempRaw.limSup);
            r.esOutlierConsumo = (kImp < stConsumoRaw.limInf || kImp > stConsumoRaw.limSup);

            r.cargaLimpia = aplicarCapping(cImp, stCargaRaw.limInf, stCargaRaw.limSup);
            r.tempLimpia = aplicarCapping(tImp, stTempRaw.limInf, stTempRaw.limSup);
            r.consumoLimpio = aplicarCapping(kImp, stConsumoRaw.limInf, stConsumoRaw.limSup);
        }

        List<Double> tempsClean = new ArrayList<>();
        List<Double> consumosClean = new ArrayList<>();
        for (Registro r : registros) {
            tempsClean.add(r.tempLimpia);
            consumosClean.add(r.consumoLimpio);
        }
        Stats stTempClean = calcularStats(tempsClean);
        Stats stConsumoClean = calcularStats(consumosClean);

        for (Registro r : registros) {
            r.tempZScore = (r.tempLimpia - stTempClean.media) / stTempClean.std;
            r.consumoZScore = (r.consumoLimpio - stConsumoClean.media) / stConsumoClean.std;
            r.tempMinMax = (r.tempLimpia - stTempClean.min) / (stTempClean.max - stTempClean.min);
            r.consumoMinMax = (r.consumoLimpio - stConsumoClean.min) / (stConsumoClean.max - stConsumoClean.min);
        }

        List<Double> grupoMat = new ArrayList<>();
        List<Double> grupoVesp = new ArrayList<>();
        for (Registro r : registros) {
            if ("Matutino".equalsIgnoreCase(r.turno)) grupoMat.add(r.consumoLimpio);
            if ("Vespertino".equalsIgnoreCase(r.turno)) grupoVesp.add(r.consumoLimpio);
        }
        double[] resT = pruebaTStudent(grupoVesp, grupoMat);
        double[] resReg = regresionLinealYPearson(tempsClean, consumosClean);

        double[][] puntos = new double[registros.size()][2];
        for (int i = 0; i < registros.size(); i++) {
            puntos[i][0] = registros.get(i).tempZScore;
            puntos[i][1] = registros.get(i).consumoZScore;
        }

        Map<Integer, Double> siluetas = new LinkedHashMap<>();
        int mejorK = 2;
        double mejorSilueta = -1.0;
        int[] mejoresAsignaciones = null;

        for (int k = 2; k <= 4; k++) {
            int[] asig = ejecutarKMeans(puntos, k, 42L);
            double sil = calcularSilueta(puntos, asig, k);
            siluetas.put(k, sil);
            if (sil > mejorSilueta) {
                mejorSilueta = sil;
                mejorK = k;
                mejoresAsignaciones = asig;
            }
        }

        double[] promedioCluster = new double[mejorK];
        int[] conteoCluster = new int[mejorK];
        for (int i = 0; i < registros.size(); i++) {
            int c = mejoresAsignaciones[i];
            promedioCluster[c] += registros.get(i).consumoLimpio;
            conteoCluster[c]++;
        }
        Integer[] ordenClusters = new Integer[mejorK];
        for (int c = 0; c < mejorK; c++) {
            promedioCluster[c] = conteoCluster[c] > 0 ? promedioCluster[c] / conteoCluster[c] : 0;
            ordenClusters[c] = c;
        }
        Arrays.sort(ordenClusters, Comparator.comparingDouble(c -> promedioCluster[c]));

        Map<Integer, Integer> mapaOrden = new HashMap<>();
        for (int idx = 0; idx < mejorK; idx++) {
            mapaOrden.put(ordenClusters[idx], idx);
        }

        String[] etiquetas = {
            "Operacion Ligera (Bajo Consumo)",
            "Carga Moderada Estable",
            "Alta Demanda Termica y Energetica",
            "Pico Critico"
        };

        for (int i = 0; i < registros.size(); i++) {
            int cOrdenado = mapaOrden.get(mejoresAsignaciones[i]);
            registros.get(i).cluster = cOrdenado;
            registros.get(i).nombreSegmento = etiquetas[Math.min(cOrdenado, etiquetas.length - 1)];
        }

        exportarCSVProcesado("datos_procesados.csv", registros);
        exportarResumenJSON("resumen_analisis.json", stTempRaw, stTempClean, stConsumoRaw, stConsumoClean,
                resT, resReg, siluetas, mejorK, mejorSilueta);

        System.out.println("==========================================");
        System.out.println("PROCESAMIENTO JAVA COMPLETADO CON EXITO");
        System.out.println("Archivos generados: datos_procesados.csv y resumen_analisis.json");
        System.out.printf(Locale.US, "Mejor k (K-means): %d | Silueta: %.4f%n", mejorK, mejorSilueta);
        System.out.printf(Locale.US, "Pearson (Temp vs Consumo): r = %.4f (R2 = %.4f)%n", resReg[2], resReg[3]);
        System.out.printf(Locale.US, "Prueba t (Vesp vs Mat): t = %.4f, p = %.6f%n", resT[0], resT[2]);
        System.out.println("==========================================");
    }

    static List<Registro> leerCSV(String ruta) throws IOException {
        List<Registro> lista = new ArrayList<>();
        List<String> lineas = Files.readAllLines(Paths.get(ruta), StandardCharsets.UTF_8);
        for (int i = 1; i < lineas.size(); i++) {
            String linea = lineas.get(i).trim();
            if (linea.isEmpty()) continue;
            String[] p = linea.split(",", -1);
            Registro r = new Registro();
            r.id = Integer.parseInt(p[0].trim());
            r.estacion = p[1].trim();
            r.turno = p[2].trim();
            r.cargaCpu = p[3].trim().isEmpty() ? null : Double.parseDouble(p[3].trim());
            r.temperatura = p[4].trim().isEmpty() ? null : Double.parseDouble(p[4].trim());
            r.consumoKwh = p[5].trim().isEmpty() ? null : Double.parseDouble(p[5].trim());
            r.horasUso = p[6].trim().isEmpty() ? null : Double.parseDouble(p[6].trim());
            lista.add(r);
        }
        return lista;
    }

    static List<Double> extraerNoNulos(List<Registro> lista, String campo) {
        List<Double> res = new ArrayList<>();
        for (Registro r : lista) {
            Double v = null;
            if ("carga".equals(campo)) v = r.cargaCpu;
            else if ("temp".equals(campo)) v = r.temperatura;
            else v = r.consumoKwh;
            if (v != null) res.add(v);
        }
        return res;
    }

    static Stats calcularStats(List<Double> datos) {
        Stats s = new Stats();
        List<Double> ord = new ArrayList<>(datos);
        Collections.sort(ord);
        int n = ord.size();

        double suma = 0;
        for (double v : ord) suma += v;
        s.media = suma / n;
        s.mediana = percentil(ord, 50);
        s.min = ord.get(0);
        s.max = ord.get(n - 1);
        s.rango = s.max - s.min;

        double sq = 0;
        for (double v : ord) sq += Math.pow(v - s.media, 2);
        s.std = Math.sqrt(sq / (n - 1));

        s.q1 = percentil(ord, 25);
        s.q3 = percentil(ord, 75);
        s.iqr = s.q3 - s.q1;
        s.limInf = s.q1 - 1.5 * s.iqr;
        s.limSup = s.q3 + 1.5 * s.iqr;
        return s;
    }

    static double percentil(List<Double> ord, double p) {
        double pos = (p / 100.0) * (ord.size() - 1);
        int base = (int) Math.floor(pos);
        double resto = pos - base;
        if (base + 1 < ord.size()) {
            return ord.get(base) + resto * (ord.get(base + 1) - ord.get(base));
        }
        return ord.get(base);
    }

    static double aplicarCapping(double val, double inf, double sup) {
        if (val < inf) return inf;
        if (val > sup) return sup;
        return val;
    }

    static double[] pruebaTStudent(List<Double> a, List<Double> b) {
        Stats sa = calcularStats(a);
        Stats sb = calcularStats(b);
        int na = a.size(), nb = b.size();
        double diff = sa.media - sb.media;
        double varA = sa.std * sa.std;
        double varB = sb.std * sb.std;
        double se = Math.sqrt(varA / na + varB / nb);
        double tStat = diff / se;

        double num = Math.pow(varA / na + varB / nb, 2);
        double den = (Math.pow(varA / na, 2) / (na - 1)) + (Math.pow(varB / nb, 2) / (nb - 1));
        double gl = num / den;

        double tCrit = 2.024;
        double icInf = diff - tCrit * se;
        double icSup = diff + tCrit * se;
        double pVal = 2.0 * (1.0 - normalCDF(Math.abs(tStat)));
        return new double[]{tStat, gl, pVal, diff, icInf, icSup};
    }

    static double[] regresionLinealYPearson(List<Double> x, List<Double> y) {
        int n = x.size();
        double sx = 0, sy = 0;
        for (int i = 0; i < n; i++) {
            sx += x.get(i);
            sy += y.get(i);
        }
        double mx = sx / n, my = sy / n;
        double sxy = 0, sxx = 0, syy = 0;
        for (int i = 0; i < n; i++) {
            double dx = x.get(i) - mx;
            double dy = y.get(i) - my;
            sxy += dx * dy;
            sxx += dx * dx;
            syy += dy * dy;
        }
        double pendiente = sxy / sxx;
        double intercepto = my - pendiente * mx;
        double r = sxy / Math.sqrt(sxx * syy);
        double r2 = r * r;
        double t = r * Math.sqrt((n - 2) / (1.0 - r2));
        double pVal = 2.0 * (1.0 - normalCDF(Math.abs(t)));
        return new double[]{pendiente, intercepto, r, r2, pVal};
    }

    static double normalCDF(double z) {
        return 0.5 * (1.0 + erf(z / Math.sqrt(2.0)));
    }

    static double erf(double x) {
        double t = 1.0 / (1.0 + 0.3275911 * Math.abs(x));
        double y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
        return x >= 0 ? y : -y;
    }

    static int[] ejecutarKMeans(double[][] pts, int k, long seed) {
        int n = pts.length;
        Random rnd = new Random(seed);
        double[][] centroides = new double[k][2];
        Set<Integer> usados = new HashSet<>();
        for (int c = 0; c < k; c++) {
            int idx;
            do { idx = rnd.nextInt(n); } while (!usados.add(idx));
            centroides[c][0] = pts[idx][0];
            centroides[c][1] = pts[idx][1];
        }

        int[] asig = new int[n];
        for (int iter = 0; iter < 100; iter++) {
            boolean cambio = false;
            for (int i = 0; i < n; i++) {
                int mejorC = 0;
                double mejorD = Double.MAX_VALUE;
                for (int c = 0; c < k; c++) {
                    double d = dist(pts[i], centroides[c]);
                    if (d < mejorD) {
                        mejorD = d;
                        mejorC = c;
                    }
                }
                if (asig[i] != mejorC) {
                    asig[i] = mejorC;
                    cambio = true;
                }
            }
            if (!cambio) break;

            double[][] suma = new double[k][2];
            int[] cnt = new int[k];
            for (int i = 0; i < n; i++) {
                suma[asig[i]][0] += pts[i][0];
                suma[asig[i]][1] += pts[i][1];
                cnt[asig[i]]++;
            }
            for (int c = 0; c < k; c++) {
                if (cnt[c] > 0) {
                    centroides[c][0] = suma[c][0] / cnt[c];
                    centroides[c][1] = suma[c][1] / cnt[c];
                }
            }
        }
        return asig;
    }

    static double calcularSilueta(double[][] pts, int[] asig, int k) {
        int n = pts.length;
        double sumaSil = 0;
        for (int i = 0; i < n; i++) {
            double a = 0;
            int cntA = 0;
            for (int j = 0; j < n; j++) {
                if (i != j && asig[i] == asig[j]) {
                    a += dist(pts[i], pts[j]);
                    cntA++;
                }
            }
            a = cntA > 0 ? a / cntA : 0;

            double b = Double.MAX_VALUE;
            for (int c = 0; c < k; c++) {
                if (c == asig[i]) continue;
                double dCluster = 0;
                int cntB = 0;
                for (int j = 0; j < n; j++) {
                    if (asig[j] == c) {
                        dCluster += dist(pts[i], pts[j]);
                        cntB++;
                    }
                }
                if (cntB > 0) b = Math.min(b, dCluster / cntB);
            }
            double s = (Math.max(a, b) == 0) ? 0 : (b - a) / Math.max(a, b);
            sumaSil += s;
        }
        return sumaSil / n;
    }

    static double dist(double[] p1, double[] p2) {
        return Math.hypot(p1[0] - p2[0], p1[1] - p2[1]);
    }

    static void exportarCSVProcesado(String ruta, List<Registro> lista) throws IOException {
        try (PrintWriter pw = new PrintWriter(Files.newBufferedWriter(Paths.get(ruta), StandardCharsets.UTF_8))) {
            pw.println("id_registro,estacion,turno,carga_raw,temp_raw,consumo_raw,horas_uso,carga_limpia,temp_limpia,consumo_limpio,temp_zscore,consumo_zscore,temp_minmax,consumo_minmax,outlier_temp,outlier_consumo,cluster,segmento");
            for (Registro r : lista) {
                pw.printf(Locale.US, "%d,%s,%s,%s,%s,%s,%.2f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%b,%b,%d,%s%n",
                        r.id, r.estacion, r.turno,
                        r.cargaCpu == null ? "" : String.format(Locale.US, "%.2f", r.cargaCpu),
                        r.temperatura == null ? "" : String.format(Locale.US, "%.2f", r.temperatura),
                        r.consumoKwh == null ? "" : String.format(Locale.US, "%.2f", r.consumoKwh),
                        r.horasUso,
                        r.cargaLimpia, r.tempLimpia, r.consumoLimpio,
                        r.tempZScore, r.consumoZScore, r.tempMinMax, r.consumoMinMax,
                        r.esOutlierTemp, r.esOutlierConsumo, r.cluster, r.nombreSegmento);
            }
        }
    }

    static void exportarResumenJSON(String ruta, Stats tRaw, Stats tClean, Stats cRaw, Stats cClean,
                                    double[] resT, double[] resReg, Map<Integer, Double> siluetas,
                                    int mejorK, double mejorSilueta) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("{\n");
        sb.append(statsJson("temp_raw", tRaw)).append(",\n");
        sb.append(statsJson("temp_clean", tClean)).append(",\n");
        sb.append(statsJson("consumo_raw", cRaw)).append(",\n");
        sb.append(statsJson("consumo_clean", cClean)).append(",\n");
        sb.append(String.format(Locale.US,
                "  \"prueba_t\": {\"t_stat\": %.4f, \"gl\": %.2f, \"p_value\": %.6f, \"diff_medias\": %.4f, \"ic95_inf\": %.4f, \"ic95_sup\": %.4f},\n",
                resT[0], resT[1], resT[2], resT[3], resT[4], resT[5]));
        sb.append(String.format(Locale.US,
                "  \"regresion\": {\"pendiente\": %.4f, \"intercepto\": %.4f, \"pearson_r\": %.4f, \"r2\": %.4f, \"p_value\": %.6f},\n",
                resReg[0], resReg[1], resReg[2], resReg[3], resReg[4]));
        sb.append("  \"siluetas\": {");
        int idx = 0;
        for (Map.Entry<Integer, Double> e : siluetas.entrySet()) {
            if (idx++ > 0) sb.append(", ");
            sb.append(String.format(Locale.US, "\"k_%d\": %.4f", e.getKey(), e.getValue()));
        }
        sb.append("},\n");
        sb.append(String.format(Locale.US, "  \"mejor_k\": %d,\n  \"mejor_silueta\": %.4f\n", mejorK, mejorSilueta));
        sb.append("}\n");
        Files.writeString(Paths.get(ruta), sb.toString(), StandardCharsets.UTF_8);
    }

    static String statsJson(String nombre, Stats s) {
        return String.format(Locale.US,
                "  \"%s\": {\"media\": %.4f, \"mediana\": %.4f, \"std\": %.4f, \"min\": %.4f, \"max\": %.4f, \"rango\": %.4f, \"q1\": %.4f, \"q3\": %.4f, \"iqr\": %.4f, \"lim_inf\": %.4f, \"lim_sup\": %.4f}",
                nombre, s.media, s.mediana, s.std, s.min, s.max, s.rango, s.q1, s.q3, s.iqr, s.limInf, s.limSup);
    }
}