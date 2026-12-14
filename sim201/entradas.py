"""Conversión y validación de los campos del formulario."""
import re
import secrets
from collections.abc import Mapping, Sequence
from decimal import Decimal

from .modelo import (
    ESCALA_PROB, ESTADOS, MAX_FILAS_VISIBLES, MAX_SEMANAS, Generador, Estado, Parametros,
)

CAMPOS = (
    ("semanas", "Semanas a simular", "100000"),
    ("primera_fila", "Primera fila visible", "1"),
    ("filas_visibles", "Cantidad de filas visibles", "201"),
    ("semilla", "Semilla (opcional)", "201"),
    ("costo", "Costo de reemplazo ($)", "2400"),
    ("observaciones_a", "A · Observaciones R/M", "2"),
    ("semanas_b", "B · Intervalo (semanas)", "6"),
    ("semanas_c", "C · Edad mínima (semanas)", "4"),
)
INGRESOS = ("1000", "750", "450", "120")
MATRIZ = (
    ("0,7", "0,3", "0", "0"),
    ("0", "0,7", "0,3", "0"),
    ("0", "0", "0,6", "0,4"),
    ("0", "0", "0", "1"),
)
MAX_IMPORTE = 999_999_999_999


def entero(texto: str, nombre: str, minimo: int, maximo: int) -> int:
    texto = texto.strip()
    if not re.fullmatch(r"[0-9]{1,10}", texto) or not minimo <= int(texto) <= maximo:
        raise ValueError(f"{nombre}. Ingresá un entero entre {minimo} y {maximo}.")
    return int(texto)


def decimal_escalado(texto: str, nombre: str, decimales: int, maximo: int) -> int:
    texto = texto.strip()
    patron = rf"[0-9]{{1,{len(str(maximo))}}}(?:[.,][0-9]{{1,{decimales}}})?"
    if re.fullmatch(patron, texto):
        valor = Decimal(texto.replace(",", "."))
        if valor <= maximo:
            return int(valor * 10**decimales)
    raise ValueError(
        f"{nombre}. Ingresá un número entre 0 y {maximo}, con hasta {decimales} decimales."
    )


METODOS = ("Park-Miller", "Potencia de 2")
FORMAS = ("5 + 8k", "3 + 8k")


def configurar(metodo, forma, k, g):
    if metodo == METODOS[0]:
        return Generador()
    if metodo != METODOS[1] or forma not in FORMAS:
        raise ValueError("Elegí un método y una forma de a válidos.")
    exponente = entero(g, "g", 3, 31)
    modulo = 2**exponente
    base = 5 if forma == FORMAS[0] else 3
    factor = entero(k, "k", 0, (modulo - 1 - base) // 8)
    return Generador(metodo, base + 8 * factor, modulo, modulo // 4)


def elegir_semilla(texto, generador):
    impar = generador.nombre == METODOS[1]
    if not texto.strip():
        if impar:
            return 2 * secrets.randbelow(generador.m // 2) + 1
        return 1 + secrets.randbelow(generador.m - 1)
    valor = entero(texto, "Semilla", 1, generador.m - 1)
    if impar and valor % 2 == 0:
        raise ValueError("Con módulo potencia de 2, la semilla debe ser impar.")
    return valor


def leer_parametros(
    campos: Mapping[str, str], inicial: str, ingresos: Sequence[str],
    probabilidades: Sequence[Sequence[str]],
    generador: Generador = Generador(),
) -> Parametros:
    nombres = {clave: nombre for clave, nombre, _ in CAMPOS}
    semanas = entero(campos["semanas"], nombres["semanas"], 1, MAX_SEMANAS)
    fila_inicio = entero(campos["primera_fila"], nombres["primera_fila"], 0, semanas)
    filas_visibles = entero(campos["filas_visibles"], nombres["filas_visibles"], 1, MAX_FILAS_VISIBLES)
    semilla = elegir_semilla(campos["semilla"], generador)
    if inicial not in ESTADOS:
        raise ValueError("Elegí uno de los cuatro estados iniciales.")
    if len(ingresos) != len(ESTADOS):
        raise ValueError("Ingresá un importe para cada estado.")
    if len(probabilidades) != len(ESTADOS) or any(len(fila) != len(ESTADOS) for fila in probabilidades):
        raise ValueError("La matriz tiene que tener cuatro filas y cuatro columnas.")

    matriz = []
    for estado, fila in zip(ESTADOS, probabilidades):
        valores = tuple(
            decimal_escalado(texto, f"Probabilidad de {estado} a {destino}", 10, 1)
            for destino, texto in zip(ESTADOS, fila)
        )
        if sum(valores) != ESCALA_PROB:
            raise ValueError(f"Las probabilidades de la fila {estado} tienen que sumar exactamente 1.")
        matriz.append(valores)

    return Parametros(
        semanas, fila_inicio, filas_visibles, semilla, Estado(ESTADOS.index(inicial)),
        tuple(decimal_escalado(texto, f"Ingreso de {estado}", 2, MAX_IMPORTE)
              for estado, texto in zip(ESTADOS, ingresos)),
        decimal_escalado(campos["costo"], nombres["costo"], 2, MAX_IMPORTE),
        tuple(matriz),
        entero(campos["observaciones_a"], nombres["observaciones_a"], 1, MAX_SEMANAS),
        entero(campos["semanas_b"], nombres["semanas_b"], 1, MAX_SEMANAS),
        entero(campos["semanas_c"], nombres["semanas_c"], 1, MAX_SEMANAS),
        generador,
    )
