# Tablero de ejecución presupuestal · Región Ica 2021–2026

Trabajo final de Inteligencia de Negocios (UTP Ica, Ing. de Sistemas, 2026-2). Es un tablero de Power BI
(`project/TF_BI.pbip`) hecho con datos abiertos del MEF: gasto devengado (F1), ingreso recaudado (F2) y seguimiento
de proyectos de inversión (F3).

> Los datos **no están en git** (`datos/` y `datos_ica/` están en `.gitignore`). Si abres el `.pbip` recién clonado,
> Power BI muestra "No se encuentra la carpeta …\datos_ica\F1_Gasto\*". Hay que hacer los pasos 2 y 3 antes.

## 1. Requisitos

| Qué | Versión | Para qué |
|---|---|---|
| Windows | 10 u 11 | Power BI Desktop solo funciona en Windows |
| Power BI Desktop | Reciente (2025 o posterior) | Abrir el proyecto (`.pbip` con TMDL y PBIR) |
| Python | **3.14** (probado con 3.14.7), en el PATH | Generar `datos_ica/` y los scripts de cada fase |
| Espacio en disco | ≈ 20 GB | CSV nacionales del MEF (≈ 18 GB) + extracción de Ica (≈ 400 MB) |
| Node.js + `powerbi-report-author` | Opcional | Solo para regenerar el informe (`generar_informe.py`) |

Comprueba Python con `python --version`. Cada script crea su propio entorno (`scripts/faseN/.venv`) e instala sus
paquetes (`requirements.txt`) la primera vez; no hace falta instalar nada a mano.

## 2. Conseguir los datos

Elige **una** de las dos opciones.

### Opción A: descargar `datos_ica.zip` (rápido, recomendada)
1. Descarga [`datos_ica.zip`](https://github.com/LeninTF/business-intelligence/releases/latest/download/datos_ica.zip)
   (≈ 20 MB) desde la sección *Releases* del repositorio.
2. Descomprímelo en la **raíz del repositorio** (*clic derecho → Extraer todo* y elegir la carpeta
   `business-intelligence`). El zip ya trae la carpeta `datos_ica\`; no la pongas dentro de otra carpeta. Debe quedar así:

```
business-intelligence/
└── datos_ica/
    ├── F1_Gasto/        2021-Gasto-Devengado.csv … 2026-Gasto-Devengado-Mensual.csv
    ├── F2_Ingreso/      2021-Ingreso-Recaudado.csv … 2026-Ingreso-Recaudado-Mensual.csv
    ├── F3_Proyectos/    2021-Seguimiento-PI.csv … 2026-Seguimiento-PI.csv
    └── manifiesto.csv
```

Si se extrae mal (por ejemplo `datos_ica\datos_ica\F1_Gasto`), Power BI muestra el error "No se encuentra la carpeta".

Los datos del zip son de la descarga del MEF del 07/12/2026, con corte en 2026-09.

**Para publicar datos nuevos** (después de correr la Opción B), con Power BI cerrado y desde la raíz:
```powershell
Compress-Archive -Path datos_ica -DestinationPath datos_ica.zip -Force
gh release create datos-AAAA-MM-DD datos_ica.zip --title "Datos Ica (descarga AAAA-MM-DD)" --notes "Corte 2026-MM"
```
El enlace de arriba apunta siempre al último Release.

### Opción B: generarla desde los CSV del MEF
1. Descarga los CSV del portal de datos abiertos del MEF y ponlos en `datos/`, **sin renombrarlos**, un archivo por
   año (2021–2026) en cada carpeta. Los nombres son los que aparecen en la estructura de arriba:
   `datos/F1_Gasto/`, `datos/F2_Ingreso/` y `datos/F3_Proyectos/`. No mezcles versiones "Trimestral" ni archivos viejos.
2. Desde la raíz del repositorio, en PowerShell:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\fase1\run.ps1
   ```
   Lee los CSV nacionales en streaming y escribe en `datos_ica/` solo las filas de Ica (departamento 11, niveles R y M).
   Tarda varios minutos. Al final revisa `datos_ica/manifiesto.csv`: la columna `estado` debe decir `OK` en todas las filas.
3. Opcional: `python scripts/fase0/fase0.py --verificar-config` comprueba que los nombres de columna siguen iguales.

## 3. Indicar la ruta del proyecto en Power BI

El modelo busca los datos en `pRutaProyecto\datos_ica\`. Por defecto `pRutaProyecto` vale
`C:\ProyectosGit\business-intelligence`.

- **Lo más fácil:** clona el repositorio justo en `C:\ProyectosGit\business-intelligence`. Así no cambias nada.
- **Si lo clonaste en otra carpeta** (por ejemplo `C:\Users\USER\Documents\GitHub\business-intelligence`):
  1. Abre `project/TF_BI.pbip`.
  2. *Inicio → Transformar datos → Editar parámetros*.
  3. Cambia `pRutaProyecto` por la carpeta raíz de tu clon (la que contiene `datos_ica\`), **sin** `\datos_ica` al final.
  4. Deja `pOrigenDatos = Ica`.
  5. *Aplicar cambios* y luego *Actualizar*.
  6. No subas a git ese cambio de ruta (queda en `project/TF_BI.SemanticModel/definition/expressions.tmdl`).
     `generar_tmdl.py` vuelve a poner la ruta de `scripts/fase1/etl.pq`.

## 4. Abrir el tablero

1. Abre `project/TF_BI.pbip` con Power BI Desktop.
2. Si aparece "Algunas de las tablas tienen datos incompletos o no tienen datos", pulsa **Actualizar ahora**
   (o *Inicio → Actualizar*). La primera carga tarda unos minutos.
3. Si aparece "Habilitar objetos visuales de script", pulsa **Habilitar** (es el visual de Python de la página 7).
4. Comprueba la cabecera: el corte de datos debe decir **2026-09**. Los valores esperados por visual están en
   `fase3/lista_revision.md`.

### Visual de Python (solo página 7; opcional)
Todo el tablero funciona sin Python, salvo un visual de la página 7 (la imagen de arriba muestra la misma figura).
Para verlo:
1. Instala los paquetes en el Python que usará Power BI:
   `python -m pip install pandas numpy matplotlib scikit-learn`.
2. *Archivo → Opciones y configuración → Opciones → Scripts de Python* → elige la carpeta de **ese mismo** Python.
3. Reinicia Power BI Desktop.

Más detalle en `docs/guia_tablero.md` (pasos manuales de la página 7) y `fase4/PRUEBA_SIN_PYTHON.md`.

## 5. Regenerar el modelo o el informe (solo si cambias las fuentes)

No edites el modelo ni el informe a mano en Power BI: se pierde al regenerar. Edita las fuentes y ejecuta los
comandos con **Power BI Desktop cerrado**, en este orden:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fase4\run.ps1   # solo si cambiaron los datos
python scripts/fase1/generar_tmdl.py                             # modelo semántico
python scripts/fase3/generar_informe.py                          # páginas del informe
```

| Fuente | Qué contiene |
|---|---|
| `scripts/fase1/etl.pq` | Power Query (parámetros, lectura y limpieza) |
| `modelo/tablas_calculadas.dax`, `modelo/relaciones.txt`, `modelo/medidas.dax` | Modelo, relaciones y medidas |
| `informe/paginas.yaml`, `informe/tema.json` | Páginas, visuales y tema |

`generar_tmdl.py` solo usa la biblioteca estándar. `generar_informe.py` necesita `pyyaml`
(`python -m pip install -r scripts/fase3/requirements.txt`) y
`npm install -g @microsoft/powerbi-report-authoring-cli`.

## 6. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| "File or Folder: No se encuentra la carpeta '…\datos_ica\F1_Gasto\\*'" con **tu** ruta | Falta `datos_ica/` (no está en git) | Paso 2 (copiarla o generarla) y luego *Actualizar* |
| Mismo error con **otra** ruta (por ejemplo `C:\ProyectosGit\…` en otra PC) | `pRutaProyecto` apunta a la carpeta de otra persona | Paso 3 |
| Error sobre `manifiesto.csv` o el cuadro de calidad (página 6) vacío | `datos_ica/` incompleta o copiada sin el manifiesto | Copiar la carpeta entera o volver a correr `scripts\fase1\run.ps1` |
| Tarjetas con "Sin dato" o "—" y gráficos vacíos | El modelo se abrió sin cargar datos | Resolver el error de carga y pulsar *Actualizar* |
| Falta un archivo de un año (por ejemplo solo hay `2021-…` en `F1_Gasto`) | Extracción interrumpida o `datos/` incompleta | Completar `datos/` y correr de nuevo `scripts\fase1\run.ps1` |
| Error de "nivel de privacidad" al combinar consultas | Configuración de privacidad de Power BI | *Archivo → Opciones → Privacidad* → "Ignorar los niveles de privacidad" (solo hay archivos locales) |
| `run.ps1` no se puede ejecutar ("la ejecución de scripts está deshabilitada") | Directiva de ejecución de PowerShell | Usar el comando tal cual, con `-ExecutionPolicy Bypass` |
| `python` no se reconoce | Python no está en el PATH | Reinstalar Python 3.14 marcando "Add python.exe to PATH" |
| `run.ps1` falla al instalar paquetes | `.venv` creado con otra versión de Python | Borrar `scripts\faseN\.venv` y correr de nuevo |
| Visual de Python: "Can't display this visual" (`ServiceError_ExecuteSemanticQueryTransformErrorKey`) | Al Python elegido en Opciones le falta un paquete | Instalar los 4 paquetes con **ese** `python.exe` (sección 4) |
| Visual de Python: "no se encontró una instalación de Python" | No hay Python elegido en Opciones | Sección 4, o ignorarlo: la imagen muestra lo mismo |
| Power BI no abre el `.pbip` o pide activar funciones en vista previa | Versión antigua de Power BI Desktop | Actualizar Power BI Desktop, o activar en *Opciones → Características en versión preliminar*: "Guardar como proyecto de Power BI", "TMDL" y "PBIR" |
| Los cambios hechos en Desktop desaparecieron | Se corrió `generar_tmdl.py` o `generar_informe.py` | Copiar el cambio a las fuentes (sección 5) antes de regenerar |
| `generar_*.py` falla o el informe queda a medias | Power BI Desktop estaba abierto | Cerrar Power BI y repetir |
| Los totales no coinciden con `fase1/totales_esperados.csv` | Se descargaron datos más nuevos del MEF (2025–2026 cambian) | Correr `scripts\fase1\run.ps1` y revisar el corte (`pCorteManual` en `etl.pq`) |

## 7. Más documentación

- `CLAUDE.md`: decisiones (D1–D10) y reglas del proyecto.
- `docs/Especificacion_Tecnica_TF_IN_Ica.md`: diseño completo.
- `docs/guia_tablero.md`: guía de sustentación visual por visual.
- `docs/diccionario_datos.md` y `docs/modelo_relaciones.md`: diccionario y diagrama del modelo.
- `fase0/REPORTE_FASE0.md`: columnas reales, filtro de Ica y corte de 2026.
