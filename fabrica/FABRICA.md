# La fábrica de Factúralo

Instrucciones para Claude (o para quien ejecute la fábrica). Cada ejecución hace **una tanda pequeña y revisada**. No se trata de publicar mucho, sino de publicar bien.

## Reglas que no se saltan

1. **Máximo 3 páginas nuevas por ejecución.** Google castiga publicar páginas en masa.
2. **Ningún dato fiscal sin una fuente oficial de este año.** La fuente va en `fuentes` y la fecha en `revisado`.
3. **Cada página aporta algo distinto:** impuestos, documentos, reglas o preguntas propias de ese país o uso. Si solo cambiaría el nombre, no se crea.
4. **Si `fabrica/validar.py` falla, no se publica.** Se corrige o se descarta.
5. **Nunca se inventan** testimonios, cifras de uso ni opiniones.

## Pasos de cada ejecución

1. `python3 fabrica/proponer.py --añadir`: convierte lo que la gente busca en Google (si hay `search-console.csv`) en propuestas para la cola.
2. Abrir `fabrica/cola.json` y elegir hasta 3 tareas `pendiente` con la prioridad más alta (1 = primero). Las de `mantenimiento` van siempre delante cuando llega su fecha.
3. Para cada tarea:
   - **País nuevo:** buscar en la web oficial de su administración tributaria la tasa general y las reducidas, las retenciones habituales, el nombre de la identificación fiscal y si la factura electrónica es obligatoria. Añadir el país a `data/paises.json` con el mismo formato que los demás: texto propio, 3 preguntas frecuentes reales y fuentes.
   - **Herramienta nueva:** crear su plantilla en `build.py` reutilizando `paises.json` y `assets/`.
   - **Propuesta de Search Console:** decidir si merece página propia (regla 3). Si no, marcarla `descartado` con el motivo.
   - **Mantenimiento:** volver a comprobar cada dato contra su fuente y actualizar `revisado`.
4. `python3 build.py && python3 fabrica/validar.py`
5. Abrir y revisar al menos una página nueva: que los cálculos den lo mismo que un ejemplo oficial.
6. Marcar las tareas como `hecho` y apuntar en `fabrica/registro.md` qué se hizo, con fecha.
7. Hacer commit y push a `main`. GitHub publica la web y avisa a los buscadores solo.

## Ritmo recomendado

Una ejecución al día o cada dos días. Con el plan Pro de Claude da de sobra, y Google ve una web que crece de forma constante.
