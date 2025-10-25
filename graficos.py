import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import linregress
import os

print("Iniciando generación de gráficos desde archivos .XLSX (ajuste de columnas Strain/Stress)...")

# --- Nombres de los 3 archivos Excel ---
file_datos_fibras = 'DatosFibras (version 1).xlsx'
file_experimento = 'Datosfibrasexperimeto (version 1).xlsx'
file_graficos = 'Gráficoslab220mm (version 1).xlsx'

# --- Configuración de Gráficos ---
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['axes.labelweight'] = 'bold'
plt.rcParams['font.family'] = 'sans-serif'

# --- 1. Gráfico de Flexibilidad ---
print("Generando Gráfico 1: Análisis de Flexibilidad...")
try:
    if os.path.exists(file_datos_fibras):
        # Leer las dos hojas necesarias del mismo archivo Excel
        df_20mm = pd.read_excel(file_datos_fibras, sheet_name='20mm')
        df_30mm = pd.read_excel(file_datos_fibras, sheet_name='30mm')

        df_flex = pd.concat([df_20mm, df_30mm])
        df_flex = df_flex.dropna(subset=['Lo/A', 'Inversa pendiente'])

        x_flex = df_flex['Lo/A']
        y_flex = df_flex['Inversa pendiente']

        slope, intercept, r_value, p_value, std_err = linregress(x_flex, y_flex)
        Cs = intercept

        plt.figure()
        plt.scatter(x_flex, y_flex, label='Datos Experimentales', color='blue', alpha=0.7)
        line_x = np.array([0, x_flex.max()])
        line_y = slope * line_x + intercept
        plt.plot(line_x, line_y, 'r-', label=f'Ajuste lineal (y = {slope:.2e}x + {intercept:.2e})')

        plt.title('Análisis de Flexibilidad del Sistema', fontsize=16, fontweight='bold')
        plt.xlabel('Relación Lo/A ($m/m^2$)', fontsize=12)
        plt.ylabel('Inversa de la Pendiente (mm/N)', fontsize=12)
        plt.legend(fontsize=10)
        plt.annotate(f'Coeficiente de Flexibilidad (Cs) = {Cs:.2e} mm/N\n$R^2 = {r_value ** 2:.4f}$',
                     xy=(0.05, 0.9), xycoords='axes fraction',
                     bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", lw=1, alpha=0.9))

        plt.grid(True, which='both', linestyle='--', linewidth=0.5)
        plt.tight_layout()
        plt.savefig('grafico_flexibilidad.png')
        print(f"Gráfico de flexibilidad guardado. Cs = {Cs:.4e}")
    else:
        print(f"Error: No se encontró el archivo {file_datos_fibras}")

except Exception as e:
    print(f"Error al generar gráfico de flexibilidad: {e}")

# --- 2. Gráfico de Curva Esfuerzo-Deformación Representativa ---
print("\nGenerando Gráfico 2: Curva Esfuerzo-Deformación...")
try:
    sheet_rep = '21'  # Hoja del archivo 'Gráficoslab220mm'
    skip_rep = 6  # Filas a saltar

    if os.path.exists(file_graficos):
        df_rep = pd.read_excel(file_graficos, sheet_name=sheet_rep, skiprows=skip_rep)
        df_rep.columns = df_rep.columns.str.strip()  # Limpiar espacios de los nombres de columna

        # Validar si las columnas existen con los nombres EXACTOS
        if 'Strain' in df_rep.columns and 'Stress' in df_rep.columns:
            df_rep['Strain'] = pd.to_numeric(df_rep['Strain'], errors='coerce')
            df_rep['Stress'] = pd.to_numeric(df_rep['Stress'], errors='coerce')
            df_rep = df_rep.dropna(subset=['Strain', 'Stress'])

            df_rep = df_rep[df_rep['Stress'] > df_rep['Stress'].max() * 0.01]
            if not df_rep.empty:
                df_rep['Strain'] = df_rep['Strain'] - df_rep['Strain'].iloc[0]

            plt.figure()
            plt.plot(df_rep['Strain'] * 100, df_rep['Stress'], color='darkred', linewidth=2)
            plt.title(f'Curva Esfuerzo-Deformación Representativa (Hoja {sheet_rep})', fontsize=16, fontweight='bold')
            plt.xlabel('Deformación (%)', fontsize=12)
            plt.ylabel('Esfuerzo (MPa)', fontsize=12)
            plt.grid(True, which='both', linestyle='--', linewidth=0.5)
            plt.tight_layout()
            plt.savefig('grafico_curva_representativa.png')
            print("Gráfico de curva representativa guardado.")
        else:
            print(
                f"Error: No se encontraron las columnas 'Strain' o 'Stress' en {file_graficos} - Hoja {sheet_rep}. Columnas disponibles: {df_rep.columns.tolist()}")
    else:
        print(f"Error: No se encontró el archivo representativo: {file_graficos}")

except Exception as e:
    print(f"Error al generar curva representativa: {e}")

# --- 3. Agregación de Datos (Módulo, Resistencia, Deformación) ---
print("\nGenerando Gráficos 3-7: Boxplots, Weibull y Predicción...")
print("Paso 3.1: Agregando datos de 30 ensayos...")

modulos = []
resistencias = []
deformaciones = []

# 3.1.1 Cargar Módulos
try:
    if os.path.exists(file_datos_fibras):
        df_mod = pd.read_excel(file_datos_fibras, sheet_name='Hoja1')
        df_mod.columns = df_mod.columns.str.strip()
        modulos = pd.to_numeric(df_mod['Módulo lineal'], errors='coerce').dropna().head(30).tolist()
        print(f"Módulos cargados: {len(modulos)} valores.")
    else:
        print(f"Advertencia: No se encontró el archivo de módulos {file_datos_fibras}")
except Exception as e:
    print(f"Error cargando módulos: {e}")

# 3.1.2 Cargar Resistencia y Deformación (bucle para los 30 ensayos)
# Mapa que define el archivo, la hoja y las filas a saltar para cada uno de los 30 ensayos
file_skips_map = {}

# Añadir hojas del archivo 'Datosfibrasexperimeto (version 1).xlsx'
for i in range(1, 11):
    sheet_name = f'Hoja{i}'
    skip_rows = 6  # Ya que confirmaste que está en la fila 7
    file_skips_map[sheet_name] = (file_experimento, skip_rows)

# Añadir hojas del archivo 'Gráficoslab220mm (version 1).xlsx'
for i in range(21, 41):
    sheet_name = str(i)
    skip_rows = 6  # Ya que confirmaste que está en la fila 7
    file_skips_map[sheet_name] = (file_graficos, skip_rows)

for sheet_name, (file_name, skip) in file_skips_map.items():
    try:
        if not os.path.exists(file_name):
            print(f"Advertencia: No se encontró {file_name}, saltando hoja {sheet_name}.")
            continue

        df = pd.read_excel(file_name, sheet_name=sheet_name, skiprows=skip)
        df.columns = df.columns.str.strip()

        # Validar si las columnas existen con los nombres EXACTOS
        if 'Strain' in df.columns and 'Stress' in df.columns:
            df['Stress'] = pd.to_numeric(df['Stress'], errors='coerce')
            df['Strain'] = pd.to_numeric(df['Strain'], errors='coerce')
            df = df.dropna(subset=['Stress', 'Strain'])

            if not df.empty:
                max_stress = df['Stress'].max()
                strain_at_max_stress = df.loc[df['Stress'].idxmax()]['Strain']

                resistencias.append(max_stress)
                deformaciones.append(strain_at_max_stress)
            else:
                print(f"Advertencia: Hoja {sheet_name} en {file_name} está vacía después de limpieza.")
        else:
            print(
                f"Error: No se encontraron las columnas 'Strain' o 'Stress' en {file_name} - Hoja {sheet_name}. Columnas disponibles: {df.columns.tolist()}")

    except Exception as e:
        print(f"Error procesando {file_name} - Hoja {sheet_name}: {e}")

print(f"Resistencias cargadas: {len(resistencias)} valores.")
print(f"Deformaciones cargadas: {len(deformaciones)} valores.")

# Validar que tengamos 30 valores en todas las listas
expected_count = 30
min_data_points = 0
if not (len(modulos) == expected_count and len(resistencias) == expected_count and len(
        deformaciones) == expected_count):
    print(f"\nADVERTENCIA: El número de puntos de datos es inconsistente con {expected_count} esperados.")
    print(f"Módulos: {len(modulos)}, Resistencias: {len(resistencias)}, Deformaciones: {len(deformaciones)}")
    # Ajustar para usar el menor número de datos disponibles para no fallar
    min_data_points = min(len(modulos), len(resistencias), len(deformaciones))
    if min_data_points > 1:  # Necesitamos al menos 2 para Weibull
        modulos = modulos[:min_data_points]
        resistencias = resistencias[:min_data_points]
        deformaciones = deformaciones[:min_data_points]
        print(f"Ajustando para usar {min_data_points} puntos de datos consistentes.")
    else:
        print("No hay suficientes datos consistentes para generar los gráficos restantes.")
        modulos, resistencias, deformaciones = [], [], []  # Vaciar si no hay suficientes
else:
    min_data_points = expected_count
    print(f"\nAgregación de datos completada. {len(modulos)} puntos de datos por propiedad.")

# --- 3.bis. Creación de Tabla de Resultados por Fibra ---
print("\nPaso 3.1.bis: Creando tabla de resultados por fibra...")
if modulos and resistencias and deformaciones:
    try:
        # Asegurarse de que los IDs coincidan con los datos (en caso de que falten algunos)
        num_muestras = len(modulos)  # Ya ajustado por min_data_points
        ids_muestras = list(file_skips_map.keys())[:num_muestras]

        data_dict = {
            "Muestra (Hoja)": ids_muestras,
            "Módulo Elástico (MPa)": modulos,
            "Resistencia (MPa)": resistencias,
            "Deformación (%)": [d * 100 for d in deformaciones]  # Convertir a %
        }
        df_resultados = pd.DataFrame(data_dict)
        df_resultados = df_resultados.set_index("Muestra (Hoja)")

        # --- Imprimir la tabla en la consola ---
        print("\n--- TABLA DE RESULTADOS POR FIBRA ---")
        # Usar to_string() para una impresión limpia en la consola
        # Se usa '%.2f' para formato de 2 decimales
        print(df_resultados.to_string(float_format="%.2f"))
        print("---------------------------------------\n")

        # --- Guardar la tabla en un archivo Excel ---
        # Se usa '%.3f' para 3 decimales en el Excel
        df_resultados.to_excel("tabla_resultados_fibras.xlsx", float_format="%.3f")
        print("Tabla de resultados también guardada en 'tabla_resultados_fibras.xlsx'\n")

    except Exception as e:
        print(f"Error al crear la tabla de resultados: {e}")
else:
    print("No se creó la tabla de resultados por falta de datos consistentes.")

# --- 3.ter. Cálculo de Promedios y Desviación Estándar ---
print("\nPaso 3.1.ter: Calculando promedios y desviación estándar...")
if modulos and resistencias and deformaciones:
    try:
        # Convertir a numpy arrays para cálculos fáciles
        mod_np = np.array(modulos)
        res_np = np.array(resistencias)
        # Convertir deformación a porcentaje para el reporte
        def_pct_np = np.array(deformaciones) * 100

        # Calcular Promedios
        mod_mean = np.mean(mod_np)
        res_mean = np.mean(res_np)
        def_mean = np.mean(def_pct_np)

        # Calcular Desviación Estándar (std)
        mod_std = np.std(mod_np)
        res_std = np.std(res_np)
        def_std = np.std(def_pct_np)

        print("\n--- RESULTADOS ESTADÍSTICOS (PROMEDIO Y DESV. ESTÁNDAR) ---")
        print(f"Módulo Elástico: \tPromedio = {mod_mean:.2f} MPa \t| Desv. Estándar = {mod_std:.2f} MPa")
        print(f"Resistencia (Tracción): Promedio = {res_mean:.2f} MPa \t| Desv. Estándar = {res_std:.2f} MPa")
        print(f"Deformación (Fractura): Promedio = {def_mean:.3f} % \t\t| Desv. Estándar = {def_std:.3f} %")
        print("-------------------------------------------------------------\n")

    except Exception as e:
        print(f"Error al calcular promedios: {e}")
else:
    print("No se calcularon promedios por falta de datos consistentes.")

# --- 4. Gráfico de Diagramas de Cajas (Box Plots) ---
print("Paso 3.2: Generando Diagramas de Cajas (Box Plots)...")
try:
    if modulos and resistencias and deformaciones:
        deformaciones_pct = [d * 100 for d in deformaciones]
        data_to_plot = [modulos, resistencias, deformaciones_pct]

        plt.figure()
        box = plt.boxplot(data_to_plot, patch_artist=True,
                          labels=['Módulo Elástico\n(MPa)',
                                  'Resistencia\n(MPa)',
                                  'Deformación\n(%)'])

        colors = ['lightblue', 'lightgreen', 'lightcoral']
        for patch, color in zip(box['boxes'], colors):
            patch.set_facecolor(color)

        plt.title(f'Distribución de Propiedades Mecánicas (n={len(modulos)})', fontsize=16, fontweight='bold')
        plt.ylabel('Valor', fontsize=12)
        plt.grid(True, which='major', axis='y', linestyle='--', linewidth=0.5)
        plt.tight_layout()
        plt.savefig('grafico_boxplots.png')
        print("Gráfico de boxplots guardado.")
    else:
        print("No hay suficientes datos para los boxplots.")
except Exception as e:
    print(f"Error al generar boxplots: {e}")

# --- 5 y 6. Gráficos de Weibull ---
print("Paso 3.3: Generando Gráficos de Weibull...")


def plot_weibull(data, title_prefix, xlabel_prefix, filename):
    """
    Genera un gráfico de Weibull y DEVUELVE los parámetros (m, sigma_0)
    """
    if not data or len(data) < 2:
        print(f"No hay suficientes datos para el gráfico de Weibull de {title_prefix}")
        return None, None

    try:
        data_clean = np.array(data)
        data_clean = data_clean[~np.isnan(data_clean) & ~np.isinf(data_clean) & (data_clean > 0)]

        if len(data_clean) < 2:
            print(f"Datos insuficientes para Weibull de {title_prefix} después de limpiar.")
            return None, None

        data_sorted = np.sort(data_clean)
        N = len(data_sorted)
        # Handle cases where Pf calculation might result in 0 or 1, which break log(-log(1-Pf))
        # This is a common numerical stability fix for Weibull plotting
        Pf = (np.arange(1, N + 1) - 0.5) / N
        Pf = np.clip(Pf, 1e-6, 1 - 1e-6)  # Ensure Pf is not exactly 0 or 1

        x_weibull = np.log(data_sorted)
        y_weibull = np.log(-np.log(1 - Pf))

        mask = ~np.isinf(x_weibull) & ~np.isinf(y_weibull) & ~np.isnan(x_weibull) & ~np.isnan(y_weibull)
        x_weibull = x_weibull[mask]
        y_weibull = y_weibull[mask]

        if len(x_weibull) < 2:
            print(f"Datos insuficientes para la regresión de Weibull de {title_prefix}.")
            return None, None

        slope, intercept, r_value, p_value, std_err = linregress(x_weibull, y_weibull)

        m = slope  # Módulo de Weibull
        sigma_0 = np.exp(-intercept / m)  # Parámetro de escala

        plt.figure()
        plt.scatter(x_weibull, y_weibull, label='Datos Experimentales', color='blue', alpha=0.7)
        line_y = slope * x_weibull + intercept
        plt.plot(x_weibull, line_y, 'r-', label=f'Ajuste lineal (y = {m:.2f}x + {intercept:.2f})')

        plt.title(f'Análisis de Weibull - {title_prefix}', fontsize=16, fontweight='bold')
        plt.xlabel(f'ln({xlabel_prefix})', fontsize=12)
        plt.ylabel('ln(-ln(1-Pf))', fontsize=12)
        plt.legend(fontsize=10)
        plt.annotate(f'Módulo (m) = {m:.3f}\nParámetro de Escala = {sigma_0:.2f}\n$R^2 = {r_value ** 2:.4f}$',
                     xy=(0.05, 0.9), xycoords='axes fraction',
                     bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", lw=1, alpha=0.9))

        plt.grid(True, which='both', linestyle='--', linewidth=0.5)
        plt.tight_layout()
        plt.savefig(filename)
        print(f"Gráfico de Weibull guardado en: {filename}")

        return m, sigma_0  # Devolver los parámetros calculados

    except Exception as e:
        print(f"Error al generar gráfico de Weibull para {title_prefix}: {e}")
        return None, None


# --- Generar los 3 gráficos de Weibull y capturar parámetros de Resistencia ---
# MODIFICADO: Capturar los valores m y s0 devueltos por la función
m_res, s0_res = plot_weibull(resistencias, 'Resistencia a la Tracción', 'Esfuerzo (MPa)',
                             'grafico_weibull_resistencia.png')
plot_weibull(modulos, 'Módulo Elástico', 'Módulo (MPa)', 'grafico_weibull_modulo.png')
plot_weibull([d * 100 for d in deformaciones], 'Deformación en Fractura', 'Deformación (%)',
             'grafico_weibull_deformacion.png')

# --- 7. Gráfico de Predicción por Tamaño (NUEVO BLOQUE) ---
print("\nPaso 3.4: Generando Gráfico de Predicción por Tamaño...")
if m_res is not None and s0_res is not None:
    try:
        # --- Parámetros Base ---
        # Asumimos 20mm basado en el nombre del archivo 'Gráficoslab220mm (version 1).xlsx'
        L1 = 20.0  # Longitud de referencia (experimental) en mm
        sigma_1 = s0_res  # Resistencia característica (Parámetro de Escala) a L1
        m = m_res  # Módulo de Weibull (pendiente)

        # --- Generar Datos de Predicción ---
        # Rango de longitudes (L2) para predecir, de 5mm a 50mm
        L2_range = np.linspace(5, 50, 100)

        # Fórmula de Weak-link scaling
        sigma_2_pred = sigma_1 * (L1 / L2_range) ** (1 / m)

        # --- Graficar ---
        plt.figure()
        plt.plot(L2_range, sigma_2_pred, color='purple', linestyle='--',
                 label=f'Predicción (m = {m:.3f})')

        # Marcar el punto experimental de referencia
        plt.scatter([L1], [sigma_1], color='red', s=100, zorder=5,
                    label=f'Dato Experimental ($L_0$={L1}mm, $\\sigma_0$={sigma_1:.2f} MPa)')

        plt.title('Predicción de Resistencia por Tamaño (Weak-link Scaling)', fontsize=16, fontweight='bold')
        plt.xlabel('Longitud de Fibra ($L_2$) (mm)', fontsize=12)
        plt.ylabel('Resistencia Característica Predicha ($\sigma_0$) (MPa)', fontsize=12)
        plt.legend(fontsize=10)
        plt.grid(True, which='both', linestyle='--', linewidth=0.5)
        plt.tight_layout()
        plt.savefig('grafico_prediccion_tamano.png')
        print("Gráfico de predicción por tamaño guardado.")

    except Exception as e:
        print(f"Error al generar gráfico de predicción por tamaño: {e}")
else:
    print(
        "No se generó el gráfico de predicción por tamaño porque los parámetros de Weibull de Resistencia no pudieron ser calculados.")

print("\n--- Proceso completado ---")
