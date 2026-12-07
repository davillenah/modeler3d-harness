# Introducción

Incorporación al modelo 3D de lo que publica cada disciplina. Resultado: @@ELEMENT_COUNT@@ elementos y @@PART_COUNT@@ piezas distintas.

# Datos de diseño

Elementos por disciplina de origen:

@@SOURCE_TABLE@@

Vistas dibujadas por el arnés a partir del modelo:

![Planta del modelo](./assets/plan.png){ width=90% }

::: {custom-style="Anexo"}
Figura 1. Planta del modelo.
:::

![Elevación del modelo](./assets/elevation.png){ width=90% }

::: {custom-style="Anexo"}
Figura 2. Elevación del modelo, vista desde el sur.
:::

# Metodología general de cálculo

Cada disciplina tiene un kit que traduce sus resultados publicados en piezas y elementos del modelo neutro. Una pieza
distinta se define una vez y cada uso es una instancia. Un kit nunca estima un dato ausente: lo declara como asunto
abierto y lo solicita a su disciplina por el contrato.

# Desarrollo del cálculo

Las posiciones, medidas y orientaciones salen de lo publicado por la disciplina; el modelo las redondea a la precisión
de la base del modelo.

# Resultados

El modelo neutro se publica como `model.neutral`, con su cantidad de elementos y los asuntos abiertos; las solicitudes viajan en el sobre.

# Conclusiones

Asuntos abiertos:

@@OPEN_MATTERS@@

Solicitudes a otras disciplinas:

@@REQUESTS@@

# Referencias

Contrato de comunicación 1.0 del arnés.

# Anexos
