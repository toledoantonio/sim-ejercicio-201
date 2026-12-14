"""Conversión y validación de los campos del formulario."""
import re
import secrets
from collections.abc import Mapping, Sequence
from decimal import Decimal

from .modelo import (
    ESCALA_PROB, ESTADOS, MAX_FILAS_VISIBLES, MAX_SEMANAS, Generador, Estado, Parametros, PYTHON, MULT, MIXTO,
)

CAMPOS = (
    ("semanas", "Semanas a simular", "100000"),
    ("primera_fila", "Primera fila visible", "1"),
    ("filas_visibles", "Cantidad de filas visibles", "201"),
    ("semilla", "Semilla (opcional)", "201"),
    ("costo", "Costo de reemplazo ($)", "2400"),
    ("observaciones_a", "A · Semanas observadas", "2"),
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


METODOS = (PYTHON, MULT, MIXTO)
FORMAS = ("5 + 8k", "3 + 8k")


def configurar(metodo, forma, k, g, c="1"):
    if metodo == PYTHON:
        return Generador()
    modulo = 2 ** entero(g, "g", 3, 31)
    if metodo == MIXTO:
        factor = entero(k, "k", 0, (modulo - 2) // 4)
        incremento = entero(c, "c", 1, modulo - 1)
        if incremento % 2 == 0:
            raise ValueError("c debe ser impar para que sea coprimo con el módulo.")
        return Generador(MIXTO, 1 + 4 * factor, modulo, modulo, incremento)
    if metodo != MULT or forma not in FORMAS:
        raise ValueError("Elegí un método y una forma de a válidos.")
    base = 5 if forma == FORMAS[0] else 3
    factor = entero(k, "k", 0, (modulo - 1 - base) // 8)
    return Generador(MULT, base + 8 * factor, modulo, modulo // 4)


def elegir_semilla(texto, generador):
    impar = generador.nombre == MULT
    limite = 2**31 if generador.nombre == PYTHON else generador.m
    if not texto.strip():
        if impar:
            return 2 * secrets.randbelow(limite // 2) + 1
        return secrets.randbelow(limite)
    valor = entero(texto, "Semilla", int(impar), limite - 1)
    if impar and valor % 2 == 0:
        raise ValueError("El multiplicativo requiere una semilla impar.")
    return valor


def leer_parametros(
    campos: Mapping[str, str], inicial: str, ingresos: Sequence[str],
    probabilidades: Sequence[Sequence[str]],
    generador: Generador = Generador(),
    estado_d: str = "Mala",
    estados_a: Sequence[str] = ("Regular", "Mala"),
    estado_c: str = "Regular",
) -> Parametros:
    nombres = {clave: nombre for clave, nombre, _ in CAMPOS}
    semanas = entero(campos["semanas"], nombres["semanas"], 1, MAX_SEMANAS)
    fila_inicio = entero(campos["primera_fila"], nombres["primera_fila"], 0, semanas)
    filas_visibles = entero(campos["filas_visibles"], nombres["filas_visibles"], 1, MAX_FILAS_VISIBLES)
    semilla = elegir_semilla(campos["semilla"], generador)
    if not estados_a or any(e not in ESTADOS for e in estados_a):
        raise ValueError("Elegí al menos un estado válido para A.")
    if estado_c not in ESTADOS:
        raise ValueError("Elegí un estado válido para C.")
    if estado_d not in ESTADOS:
        raise ValueError("Elegí un estado de reemplazo válido para D.")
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
        Estado(ESTADOS.index(estado_d)),
        frozenset(Estado(ESTADOS.index(e)) for e in estados_a),
        Estado(ESTADOS.index(estado_c)),
    )
