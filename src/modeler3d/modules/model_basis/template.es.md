# Introducción

Base común del modelo 3D del proyecto @@PROJECT_NAME@@: unidades, precisión y materiales que usan todas las piezas.

# Datos de diseño

Longitudes en @@LENGTH_UNIT@@. Los valores del modelo se redondean a @@DECIMALS@@ decimales.

Materiales definidos (@@MATERIAL_COUNT@@):

@@MATERIAL_TABLE@@

# Metodología general de cálculo

El modelo neutro es la única fuente: los guiones de SolidCraft, los archivos IFC y las vistas 2D se generan a partir de
él. Cada pieza distinta se define una vez y cada uso es una instancia. No se inventa ningún valor: lo que falta queda
como asunto abierto y se solicita a la disciplina que lo posee.

# Desarrollo del cálculo

Esta memoria no calcula: fija las convenciones que comparten las demás.

# Resultados

Las convenciones se publican como `basis.settings` para los módulos que construyen el modelo.

# Conclusiones

Toda pieza del modelo usa un material de esta lista y la precisión indicada.

# Referencias

Contrato de comunicación 1.0 del arnés.

# Anexos
