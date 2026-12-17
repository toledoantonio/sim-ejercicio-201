# Simulación de Monte Carlo · Reemplazo de una máquina

**Ejercicio 201 · Trabajo práctico programable del examen final de Simulación**

| Datos académicos | |
| --- | --- |
| Universidad | Universidad Tecnológica Nacional (UTN) |
| Facultad | Facultad Regional Córdoba (FRC) |
| Carrera | Ingeniería en Sistemas de Información |
| Asignatura | Simulación · 4.º año |
| Instancia | Examen final · Trabajo práctico programable aprobado |
| Autor | Antonio Toledo |

## Objetivo

¿Cuándo conviene reemplazar una máquina que pierde rendimiento con el uso? El simulador compara cuatro políticas de reemplazo y determina cuál obtiene el **mayor beneficio neto promedio semanal**. Reemplazar la máquina permite recuperar su rendimiento, pero cada cambio tiene un costo.

La aplicación está desarrollada en Python con una interfaz de escritorio en Tkinter. Permite modificar los parámetros, comparar las cuatro alternativas y reconstruir cada decisión a partir del vector de estado.

## Ejecución

Se necesita Python 3.10 o superior con Tkinter y una sesión gráfica. El proyecto usa únicamente la biblioteca estándar. Para comprobar que Tkinter está disponible, ejecutá `py -m tkinter` en Windows o `python3 -m tkinter` en Linux y macOS. Si tu distribución incluye Tkinter en un paquete separado, instalalo antes de continuar.

Cloná el repositorio y entrá en la carpeta del proyecto.

```bash
git clone https://github.com/toledoantonio/sim-ejercicio-201.git
cd sim-ejercicio-201
```

En Windows, ejecutá desde la raíz del proyecto

```powershell
py -m sim201
```

En Linux y macOS, ejecutá

```bash
python3 -m sim201
```

## Primera simulación

1. Pulsá **Restaurar valores del enunciado** para recuperar la configuración inicial y limpiar los resultados previos.
2. Cambiá las 100.000 semanas iniciales a **5.000**. Conservá el generador de Python y la semilla **201**.
3. Pulsá **Simular**. El resumen destaca la política con mayor neto promedio semanal e informa si hay un empate.
4. Seleccioná una política en el resumen o en el desplegable del vector. Usá **Ocultar parámetros** para ampliar la tabla y desplazate a la derecha para ver los acumuladores y las estadísticas.

### Resultados de referencia

Los importes de la tabla son promedios semanales en pesos, salvo la cantidad de reemplazos y el porcentaje de semanas con reemplazo.

| Política | Reemplazos | Ingreso medio | Costo medio | Semanas con reemplazo | Neto medio |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 660 | $ 819,15 | $ 316,80 | 13,20 % | $ 502,35 |
| B | 833 | $ 799,69 | $ 399,84 | 16,66 % | $ 399,85 |
| **C** | **721** | **$ 849,64** | **$ 346,08** | **14,42 %** | **$ 503,56** |
| D | 546 | $ 758,61 | $ 262,08 | 10,92 % | $ 496,53 |

En esta corrida, C obtiene $ 6.040 más de beneficio neto acumulado que A. Los ingresos adicionales compensan el costo de 61 reemplazos extra. La diferencia es de apenas $ 1,208 por semana. Para evaluar si esa ventaja se mantiene, se puede repetir el experimento con distintas semillas.

## Modelo semanal

La máquina inicial está en estado Excelente, tiene edad cero y ya está disponible. Cada reemplazo cuesta $ 2.400. Los estados, las probabilidades de transición y los ingresos iniciales son los siguientes.

| Estado operativo | Excelente | Buena | Regular | Mala | Ingreso semanal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Excelente | 0,70 | 0,30 | 0 | 0 | $ 1.000 |
| Buena | 0 | 0,70 | 0,30 | 0 | $ 750 |
| Regular | 0 | 0 | 0,60 | 0,40 | $ 450 |
| Mala | 0 | 0 | 0 | 1 | $ 120 |

Cada fila de probabilidades debe sumar exactamente 1. El ingreso se configura por separado. Se admite coma o punto decimal, sin separador de miles, con hasta diez decimales para probabilidades y dos para importes.

### Políticas de reemplazo

| Política | Regla inicial | Parámetros configurables |
| --- | --- | --- |
| A | Reemplazar en la segunda semana observada en Regular o Mala para la misma máquina. Las observaciones pueden ser no consecutivas. | Cantidad de observaciones y uno o más estados. |
| B | Reemplazar después de seis semanas completas de uso, independientemente del estado. El primer cambio ocurre al inicio de la semana 7. | Intervalo de uso. |
| C | Esperar hasta que se cumplan ambas condiciones, cuatro semanas completas de uso y haber alcanzado Regular o peor. Se aplica la que ocurra más tarde. | Edad mínima y umbral de deterioro. |
| D | Reemplazar al observar exactamente el estado Mala. | Estado exacto de reemplazo. |

### Construcción del vector de estado

Cada iteración representa una semana. Las 22 columnas se agrupan en tiempo, estado inicial, política de reemplazo, transición, estado final, resultado semanal, acumuladores y estadísticas.

1. Se recuperan el estado siguiente, la edad y el contador del cierre anterior.
2. Se actualizan las observaciones de la máquina y se decide si corresponde reemplazarla.
3. Si hay reemplazo, la máquina nueva trabaja esa misma semana en Excelente, se registra el costo y se reinicia su contador. Cierra la semana con edad 1.
4. Se registra el ingreso del estado operativo. Con un número pseudoaleatorio (RND) se selecciona el primer límite acumulado estrictamente mayor que el RND en la fila de transición correspondiente.
5. Se actualizan los acumuladores y se calculan los promedios sobre todas las semanas transcurridas.

En A y C el primer contador incluye la observación actual. El contador final refleja la decisión tomada. En B y D ambos muestran un guion porque no intervienen en la decisión. Para ver un ejemplo, revisá la semana 94 de C en la corrida de referencia. La máquina llega a tres observaciones, cumple la edad mínima y se reemplaza. El contador final vuelve a cero.

### Indicadores

- **Neto promedio semanal** = (ingresos acumulados − costos acumulados) ÷ semanas transcurridas.
- **Ingreso promedio semanal** = ingresos acumulados ÷ semanas transcurridas.
- **Costo promedio semanal** = costos acumulados ÷ semanas transcurridas.
- **Porcentaje de semanas con reemplazo** = 100 × reemplazos acumulados ÷ semanas transcurridas.

Los importes se acumulan en centavos. La comparación usa el neto promedio sin redondear. En la semana 0 se muestran guiones para evitar dividir por cero.

## Generación de números pseudoaleatorios

Cada política reinicia el generador con la misma semilla y consume un RND por semana, incluso en transiciones deterministas. Así se comparan las decisiones bajo una secuencia común. Si la semilla queda vacía, el programa elige una para la corrida y la muestra en el resumen. Para reproducirla, conservá la semilla, el método y los demás parámetros.

| Método | Configuración |
| --- | --- |
| Python, predeterminado | `random.Random(semilla).random()`. Semilla entre 0 y 2.147.483.647. |
| Congruencial multiplicativo | `a = 3 + 8k` o `5 + 8k`, con `c = 0`. Semilla impar entre 1 y m − 1. Período m/4. |
| Congruencial lineal mixto | `a = 1 + 4k`, con c impar entre 1 y m − 1. Semilla entre 0 y m − 1. Período m. |

Los métodos congruenciales usan `m = 2^g`, con g entre 3 y 31, k entero no negativo y a menor que m. Calculan `X siguiente = (a × X + c) mod m` y dividen el resultado por m para obtener un RND en [0, 1). Si el horizonte supera el período, la aplicación avisa antes de continuar.

## Rendimiento y visualización

El simulador admite de 1 a **1.000.000 de semanas por política**. El motor trabaja con la fila anterior y la actual. Para el informe conserva la ventana solicitada de hasta 1.000 filas y el cierre, que aparece una sola vez en celeste. La semana 0 representa la inicialización.

Para inspeccionar las semanas 9.000 a 9.050 inclusive, simulá 10.000 semanas, ingresá 9000 como primera fila y 51 como cantidad. Verás esas 51 filas y la semana 10.000. Cambiar la ventana no modifica los resultados.

El cálculo se ejecuta en segundo plano. **Cancelar** descarta la corrida parcial y conserva el último resultado completo.

## Organización del código

| Archivo | Responsabilidad |
| --- | --- |
| [sim201/__main__.py](sim201/__main__.py) | Punto de entrada, interfaz, presentación del vector y estadísticas adicionales. |
| [sim201/entradas.py](sim201/entradas.py) | Valores iniciales, configuración de generadores y validación de entradas. |
| [sim201/modelo.py](sim201/modelo.py) | Estados, políticas, transiciones, simulación semanal y comparación de resultados. |
| [tests/](tests/) | Pruebas de las políticas, generadores, validaciones y resultados de referencia. |

## Pruebas automatizadas

Desde la raíz del repositorio, ejecutá en Windows

```powershell
py -m unittest discover -s tests -v
```

En Linux o macOS, usá `python3 -m unittest discover -s tests -v`.
