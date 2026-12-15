# Simulación de Monte Carlo · Ejercicio 201

Compara cuatro políticas de reemplazo de una máquina con estados Excelente, Buena, Regular y Mala. La decisión se toma al comienzo de la semana. Una máquina recién reemplazada trabaja esa misma semana en estado Excelente.

## Ejecutar

Requiere Python 3.10 o superior con Tkinter. Desde la raíz del repositorio en Windows:

```powershell
py -m sim201
py -m unittest discover -s tests -v
```

En Linux o macOS, usá `python3` en lugar de `py`. En distribuciones que empaquetan Tkinter por separado, instalá el paquete de Tkinter de la distribución.

## Usar el simulador

- Editá los parámetros, la matriz y los importes en el formulario y presioná **Simular**.
- Cada fila de la matriz debe sumar exactamente 1. Las probabilidades aceptan hasta diez decimales y los importes hasta dos. Se admite coma o punto decimal sin separador de miles.
- El horizonte admite de 1 a 1.000.000 semanas. La ventana empieza entre 0 y la semana final y admite de 1 a 1.000 filas. Por defecto muestra desde la semana 1 hasta la 201, más la última. La fila 0 representa la inicialización y se puede incluir si se la elige como inicio.
- El resumen compara `(ingresos acumulados − costos acumulados) / semanas`. Seleccioná una política para revisar su vector. La última fila se destaca en celeste y se muestra una vez.

## Modelo y defensa

Cada política reinicia el generador con la misma semilla. Se usa un RND por semana, incluso en transiciones deterministas. El destino es el primer límite acumulado estrictamente mayor que el RND en la fila del estado operativo. Los importes se acumulan en centavos.

| Política | Parámetros iniciales | Cuándo reemplaza |
|---|---|---|
| A | 2 semanas, Regular o Mala | Al contar la segunda semana en cualquiera de los estados marcados para la misma máquina. Pueden ser semanas separadas. Marcá al menos un estado. |
| B | 6 semanas | Al completar el intervalo de uso, independientemente del estado. |
| C | 4 semanas, Regular | Al cumplir la edad mínima y haber observado el estado elegido o uno peor, aunque después mejore. |
| D | Mala | Al observar exactamente el estado seleccionado. Si elegís Regular, Mala no activa D. |

Usá «Ocultar parámetros» para ampliar el vector. Volvé a simular para aplicar el cambio. La corrida parte de una máquina ya disponible, con edad cero y sin imputar una compra inicial.

El motor usa dos filas de trabajo por política y conserva para el informe únicamente la ventana y el cierre. El cálculo corre en un hilo de trabajo y la ventana permanece disponible mientras se simula.

| Punto de control | Resultado con datos originales |
| --- | --- |
| Primer RND, semilla 201 | 0,06710225875940379 |
| Primera reposición de B | Semana 7 |
| Primera reposición de C | Semana 9 |
| Primera reposición de A | Semana 10, neto semanal −$1.400 |
| Promedios de Python, 5.000 semanas y semilla 201 | A $502,35 · B $399,846 · C $503,558 · D $496,53 |
| Prueba de volumen | 100.000 semanas por política, filas 9.000 a 9.050 y fila final |

La validación está en `sim201/entradas.py`, el motor en `sim201/modelo.py` y la interfaz en `sim201/__main__.py`.

## Vector y ejecución

La cabecera superior agrupa las 22 columnas. Las observaciones cuentan los estados marcados en A y el umbral o peor en C. En B y D se muestra un guion. El contador inicial incluye la observación de esa semana. Al reemplazar, la nueva máquina opera en Excelente y cierra con edad 1 y cero observaciones. El par RND condición siguiente y Condición siguiente registra la transición semanal. El promedio es el neto acumulado dividido por las semanas transcurridas.

El progreso suma las semanas de las cuatro políticas. Cancelar descarta la corrida parcial y mantiene los resultados completos anteriores. La ventana muestra como máximo 1.000 filas por política más la fila final si queda fuera del intervalo. Para verificar el límite, probar 1.000.000 semanas desde 999001 con 1000 filas. La última debe aparecer una sola vez.

## Generador configurable

Dejá la semilla vacía para sortear una sola semilla por ejecución. Para repetir, copiá el valor del resumen y conservá el método y sus parámetros. Los tres modos generan valores en [0, 1).

- Python es el predeterminado. Cada política crea random.Random(semilla) y llama a random() una vez por semana. La interfaz admite semillas entre 0 y 2147483647.
- Congruencial multiplicativo. Elegí a = 3 + 8k o 5 + 8k. Se exige semilla impar entre 1 y m−1. El período es m/4.
- Congruencial lineal mixto. Se calcula a = 1 + 4k. Elegí c impar entre 1 y m−1 y semilla entre 0 y m−1. El período es m.

Los congruenciales usan m = 2^g con 3 ≤ g ≤ 31, k entero no negativo y a < m. El siguiente entero es (a × X + c) mod m con c = 0 en el multiplicativo. Se divide por m para excluir 1. Si las semanas superan el período se pide confirmación.

La planilla anterior usa Park-Miller. Compará el orden de las columnas, las reglas y las fórmulas. La secuencia, los resultados y las semanas de reemplazo pueden diferir. En el PDF anterior cambiaron las referencias de líneas. Buscá configurar y elegir_semilla en entradas.py, Generador.secuencia y simular_politica en modelo.py y actualizar_generador en __main__.py.

El resumen y el vector muestran también el ingreso y costo promedio semanal y el porcentaje de semanas con reemplazo. Se dividen los acumulados por todas las semanas transcurridas, incluso si la ventana empieza más tarde. La semana cero muestra guiones. La ganadora se determina por el neto promedio semanal.
