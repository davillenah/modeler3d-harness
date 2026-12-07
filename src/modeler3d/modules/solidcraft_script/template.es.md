# Introducción

Guion de comandos de SolidCraft escrito a partir del modelo neutro: @@COMMAND_COUNT@@ comandos.

# Datos de diseño

Lo que debe construir el guion, según el modelo: @@EXPECTED_BODIES@@ cuerpos y @@EXPECTED_VOLUME@@ m³.

# Metodología general de cálculo

Cada pieza distinta se construye una vez en el origen y cada elemento es una copia rígida de ella, con el nombre del
elemento. Las piezas se eliminan al final. Las longitudes de SolidCraft son milímetros. El guion se verifica midiéndolo
con la herramienta, sin tocar el modelo: la fuente es siempre el modelo neutro.

# Desarrollo del cálculo

Volumen analítico de cada pieza (caja, o sección por longitud, con hueco si tiene pared) multiplicado por sus usos.
Tolerancia de volumen: @@TOLERANCE@@ %. Tolerancia de la extensión: @@EXTENT_TOLERANCE@@ mm, medida sobre la caja que
encierra todos los cuerpos: comprueba la ubicación y la orientación de cada elemento.

# Resultados

| | Modelo | SolidCraft |
|---|---|---|
| Cuerpos | @@EXPECTED_BODIES@@ | @@MEASURED_BODIES@@ |
| Volumen (m³) | @@EXPECTED_VOLUME@@ | @@MEASURED_VOLUME@@ |
| Extensión X × Y × Z (m) | @@EXPECTED_EXTENT@@ | @@MEASURED_EXTENT@@ |

# Conclusiones

@@VERDICT@@

# Referencias

Guías de la herramienta, consultadas como datos.

# Anexos
