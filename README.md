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

En el modo Park-Miller, cada política reinicia el generador congruencial multiplicativo con la misma semilla. Con `X₀ = semilla`, el entero siguiente es `Xₙ = (16807 × Xₙ₋₁) mod 2147483647` y `RNDₙ = Xₙ / 2147483647`. Se utiliza un RND por semana, incluso en estados con transición determinista. El destino se elige por probabilidad acumulada sobre la fila del estado que efectivamente trabajó. Los cortes se comparan con enteros y los importes se acumulan en centavos.

En A se cuentan observaciones de Regular o Mala de la misma máquina. C exige tanto la edad mínima como haber observado Regular o Mala. B reemplaza al completar el intervalo de uso. D reemplaza al observar Mala. La corrida parte de una máquina ya disponible, con edad cero y sin imputar una compra inicial.

El motor usa dos filas de trabajo por política y conserva para el informe únicamente la ventana y el cierre. El cálculo corre en un hilo de trabajo y la ventana permanece disponible mientras se simula.

| Punto de control | Resultado con datos originales |
| --- | --- |
| Primer RND, semilla 201 | 3378207 / 2147483647 |
| Primera reposición de B | Semana 7 |
| Primera reposición de C | Semana 11 |
| Primera reposición de A | Semana 12, neto semanal −$1.400 |
| Promedios del Excel, 5.000 semanas y semilla 201 | A $508,07 · B $403,348 · C $509,702 · D $502,42 |
| Prueba de volumen | 100.000 semanas por política, filas 9.000 a 9.050 y fila final |

La validación está en `sim201/entradas.py`, el motor en `sim201/modelo.py` y la interfaz en `sim201/__main__.py`.

## Vector y ejecución

La cabecera superior agrupa las 19 columnas. R/M significa Regular o Mala. El contador inicial incluye la observación de esa semana. Al reemplazar, la nueva máquina opera en Excelente y cierra con edad 1 y cero observaciones. El par RND condición siguiente y Condición siguiente registra la transición semanal. El promedio es el neto acumulado dividido por las semanas transcurridas.

El progreso suma las semanas de las cuatro políticas. Cancelar descarta la corrida parcial y mantiene los resultados completos anteriores. La ventana muestra como máximo 1.000 filas por política más la fila final si queda fuera del intervalo. Para verificar el límite, probar 1.000.000 semanas desde 999001 con 1000 filas. La última debe aparecer una sola vez.

## Generador configurable

Con Park-Miller y semilla 201 se reproduce el Excel original. En ambos modos, dejar la semilla vacía genera una sola semilla válida por corrida, compartida por las cuatro políticas. El resumen conserva la semilla, a y m. Para repetir, copiá la semilla en el formulario y usá los mismos parámetros.

En Potencia de 2, elegí a = 3 + 8k o 5 + 8k, g entero entre 3 y 31 y k entero no negativo con a menor que m = 2^g. Se exige semilla impar entre 1 y m−1. El período es m/4. Con g = 31, k = 8192 y 5 + 8k se obtiene a = 65541. Para probar el aviso de período corto, usá g = 6, k = 1, semilla 1 y 17 semanas.

Ambos modos calculan X[n+1] = (a × X[n]) mod m y dividen por m para mantener RND < 1. El Excel anterior solo reproduce Park-Miller. El generador se configura en entradas.py y se aplica en modelo.py.
