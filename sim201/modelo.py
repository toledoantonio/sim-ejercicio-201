"""Modelo semanal del ejercicio 201. El dinero se acumula en centavos."""
from dataclasses import dataclass
import random
from enum import IntEnum
from fractions import Fraction
from itertools import accumulate

MAX_SEMANAS = 1_000_000
MAX_FILAS_VISIBLES = 1_000
PYTHON = "Python · random.Random"
MULT = "Congruencial multiplicativo"
MIXTO = "Congruencial lineal mixto"
ESCALA_PROB = 10**10

ESTADOS = ("Excelente", "Buena", "Regular", "Mala")
POLITICAS = ("A", "B", "C", "D")


class Estado(IntEnum):
    EXCELENTE = 0
    BUENA = 1
    REGULAR = 2
    MALA = 3


@dataclass(frozen=True, slots=True)
class Generador:
    nombre: str = PYTHON
    a: int = 0
    m: int = 0
    periodo: int | None = None
    c: int = 0

    def secuencia(self, semilla):
        if self.nombre == PYTHON:
            rng = random.Random(semilla)
            while True:
                yield rng.random()
        x = semilla
        while True:
            x = (self.a * x + self.c) % self.m
            yield x / self.m


@dataclass(frozen=True, slots=True)
class Parametros:
    semanas: int
    primera_fila: int
    filas_visibles: int
    semilla: int
    inicial: Estado
    ingresos: tuple[int, ...]
    costo: int
    matriz: tuple[tuple[int, ...], ...]
    observaciones_a: int
    semanas_b: int
    semanas_c: int
    generador: Generador = Generador()
    estado_d: Estado = Estado.MALA
    estados_a: frozenset[Estado] = frozenset((Estado.REGULAR, Estado.MALA))
    estado_c: Estado = Estado.REGULAR


@dataclass(frozen=True, slots=True)
class Fila:
    semana: int
    observado: Estado | None
    edad_inicial: int
    observaciones_decision: int
    reemplaza: bool
    en_operacion: Estado | None
    rnd: float | None
    estado_siguiente: Estado
    edad_cierre: int
    observaciones_cierre: int
    ingreso: int
    costo: int
    ingresos_acumulados: int
    costos_acumulados: int
    reemplazos: int

    @property
    def neto(self) -> int:
        return self.ingreso - self.costo

    @property
    def neto_acumulado(self) -> int:
        return self.ingresos_acumulados - self.costos_acumulados

    @property
    def promedio(self) -> Fraction:
        return Fraction(self.neto_acumulado, self.semana) if self.semana else Fraction(0)


@dataclass(frozen=True, slots=True)
class Resultado:
    politica: str
    ventana: tuple[Fila, ...]
    final: Fila
    generador: Generador
    semilla: int
    estado_d: Estado
    descripcion: str


def describir(politica: str, p: Parametros) -> str:
    if politica == "A":
        nombres = " o ".join(ESTADOS[e] for e in Estado if e in p.estados_a)
        return f"Semanas observadas en {nombres} para reemplazar: {p.observaciones_a}."
    if politica == "B":
        return f"Intervalo de uso en semanas: {p.semanas_b}, sin importar el estado."
    if politica == "C":
        umbral = ESTADOS[p.estado_c] + (" o peor" if p.estado_c != Estado.MALA else "")
        return f"Edad mínima en semanas: {p.semanas_c}. También debe haber alcanzado {umbral}."
    return f"Reemplazar al observar exactamente {ESTADOS[p.estado_d]}."


def corresponde_reemplazar(
    politica: str, estado: Estado, edad: int, observaciones: int, p: Parametros
) -> bool:
    if politica == "A":
        return observaciones >= p.observaciones_a
    if politica == "B":
        return edad >= p.semanas_b
    if politica == "C":
        return edad >= p.semanas_c and observaciones > 0
    if politica == "D":
        return estado == p.estado_d
    raise ValueError(f"Política inválida: {politica}")


def sortear_estado(rnd: float, limites: tuple[float, ...]) -> Estado:
    """El extremo superior de cada intervalo queda excluido."""
    for indice, limite in enumerate(limites):
        if rnd < limite:
            return Estado(indice)
    raise ValueError("RND fuera de los intervalos.")


def simular_politica(politica: str, p: Parametros, avance=None) -> Resultado:
    """Conserva la fila anterior y la actual, más la ventana destinada al informe."""
    limites = tuple(tuple(x / ESCALA_PROB for x in accumulate(fila)) for fila in p.matriz)
    # Cada política reinicia la misma secuencia semanal.
    secuencia = p.generador.secuencia(p.semilla)
    anterior = Fila(0, None, 0, 0, False, None, None, p.inicial, 0, 0, 0, 0, 0, 0, 0)
    ventana = [anterior] if p.primera_fila == 0 else []
    fin_ventana = min(p.semanas, p.primera_fila + p.filas_visibles - 1)

    # B y D conservan el contador informativo de reg o mala.
    estados_contados = {
        "A": p.estados_a,
        "C": frozenset(e for e in Estado if e >= p.estado_c),
    }.get(politica, (Estado.REGULAR, Estado.MALA))
#realizan los cálculos previos a construir la nueva fila
    for semana in range(1, p.semanas + 1):
        observado = anterior.estado_siguiente
        edad = anterior.edad_cierre
        observaciones = anterior.observaciones_cierre + int(observado in estados_contados)
        reemplaza = corresponde_reemplazar(politica, observado, edad, observaciones, p)
        en_operacion = Estado.EXCELENTE if reemplaza else observado
        ingreso = p.ingresos[en_operacion]
        costo = p.costo if reemplaza else 0

        rnd = next(secuencia)
        estado_siguiente = sortear_estado(rnd, limites[en_operacion])
        #construimos el vector de estado de la iteración actual
        actual = Fila(
            semana=semana,
            observado=observado,
            edad_inicial=edad,
            observaciones_decision=observaciones,
            reemplaza=reemplaza,
            en_operacion=en_operacion,
            rnd=rnd,
            estado_siguiente=estado_siguiente,
            edad_cierre=1 if reemplaza else edad + 1,
            observaciones_cierre=0 if reemplaza else observaciones,
            ingreso=ingreso,
            costo=costo,
            ingresos_acumulados=anterior.ingresos_acumulados + ingreso,
            costos_acumulados=anterior.costos_acumulados + costo,
            reemplazos=anterior.reemplazos + int(reemplaza),
        )
        if p.primera_fila <= semana <= fin_ventana:
            ventana.append(actual)
        anterior = actual
        if avance and (semana % 2000 == 0 or semana == p.semanas):
            avance(politica, semana)

    return Resultado(politica, tuple(ventana), anterior, p.generador, p.semilla, p.estado_d, describir(politica, p))


def simular(p: Parametros, avance=None) -> tuple[Resultado, ...]:
    return tuple(simular_politica(politica, p, avance) for politica in POLITICAS)


def mejores_politicas(resultados: tuple[Resultado, ...]) -> tuple[str, ...]:
    mayor = max(resultado.final.promedio for resultado in resultados)
    return tuple(r.politica for r in resultados if r.final.promedio == mayor)
