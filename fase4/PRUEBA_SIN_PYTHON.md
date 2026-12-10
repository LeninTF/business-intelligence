# Prueba del tablero en una PC sin Python

Objetivo: comprobar que el docente puede abrir el tablero y ver todas las páginas aunque su PC no tenga Python (§5.3).
Solo el visual de Python de la página 7 puede fallar; todo lo demás es nativo.

## Preparar el archivo (en la PC del equipo)

1. Regenerar todo y abrir `project/TF_BI.pbip`.
2. **Inicio → Actualizar** y esperar a que termine.
3. Comprobar en la página 7 que la previsión de V1 y V2 está configurada.
4. **Archivo → Guardar como → `TF_BI.pbix`**. El `.pbix` lleva los datos dentro: al abrirlo no se vuelven a leer los CSV.

## Probar (en una PC sin Python)

Sirve cualquier PC con Power BI Desktop en la que no esté instalado Python, o en la que *Archivo → Opciones →
Scripts de Python* no tenga ninguna carpeta elegida.

1. Copiar solo el `.pbix` (sin las carpetas `datos/` ni `datos_ica/`) y abrirlo.
2. **No** pulsar *Actualizar*: no hay CSV en esa PC, así que la actualización fallaría. El docente tampoco lo necesita.
3. Si aparece el aviso de objetos visuales de script, se puede pulsar *Habilitar* o cerrarlo; el resultado es el mismo.
4. Recorrer las páginas.

## Qué debe verse

| Página | Resultado esperado |
|---|---|
| 1 a 6 | Todo igual que en la PC del equipo: cabecera, tarjetas, gráficos, tablas y frases. Nada usa Python. |
| 7, parte de arriba | Frase, V1 y V2 con su pronóstico y banda del 95 %, tarjeta MAPE, tabla de la prueba y la nota. El pronóstico ETS es nativo. |
| 7, regresión | Barras de coeficientes, las cuatro tarjetas (R² prueba 0.61, WAPE 37.1 %, MAE S/ 2.20 M, R² entrenamiento 0.67), influenciadores clave y la **imagen** de la regresión. |
| 7, último visual | **Solo este** muestra un aviso del tipo "No se puede mostrar este objeto visual" o "Script de Python: no se encontró una instalación de Python". Es lo esperado: la imagen de arriba tiene la misma figura. |

## Si algo más falla

Anotar la página, el visual y el mensaje exacto (captura de pantalla) y enviarlos. Con el `.pbip` no hace falta enviar el
`.pbix`: basta el `visual.json` del visual que falla (`project/TF_BI.Report/definition/pages/<página>/visuals/<visual>/`).
