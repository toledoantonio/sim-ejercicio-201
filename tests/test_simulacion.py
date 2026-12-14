import unittest
from fractions import Fraction

from sim201.entradas import CAMPOS, INGRESOS, MATRIZ, leer_parametros
from sim201.modelo import (
    MODULO_RND, Estado, mejores_politicas, simular, simular_politica, sortear_estado,
)


def parametros(*, inicial="Excelente", ingresos=INGRESOS, matriz=MATRIZ, **ediciones):
    campos = {k: valor for k, _, valor in CAMPOS}
    campos["semanas"] = "5000"
    campos.update(ediciones)
    return leer_parametros(campos, inicial, ingresos, matriz)


class ValidacionTest(unittest.TestCase):
    def test_entradas_invalidas(self):
        for campo, entradas in {
            "semanas": ("", "0", "-1", "1000001", "1.2", "abc", "9" * 10_000),
            "primera_fila": ("", "-1", "5001", "2.5"),
            "filas_visibles": ("-1", "0", "1001", "NaN"),
            "semilla": ("0", "-1", str(MODULO_RND), "1,3"),
            "costo": ("-0,1", "Infinity", "1e308", "2.000,50", "3.456", "1000000000000"),
            "observaciones_a": ("", "0"),
            "semanas_b": ("0", "x"),
            "semanas_c": ("0", "1000001"),
        }.items():
            for entrada in entradas:
                with self.subTest(campo=campo, entrada=entrada[:30]), self.assertRaises(ValueError):
                    parametros(**{campo: entrada})

    def test_matriz_rechaza_probabilidades_invalidas_o_incompletas(self):
        filas_invalidas = [
            ("0,7", "0,2", "0", "0"), ("0,7", "0,4", "0", "0"),
            ("-0,1", "1", "0", "0"), ("2", "0", "0", "0"),
            ("NaN", "0", "0", "0"), ("1e0", "0", "0", "0"),
            ("0,99999999999", "0,00000000001", "0", "0"),
            ("0,7", "0,3", "", "0"), ("1", "0", "0"),
        ]
        for fila in filas_invalidas:
            with self.subTest(fila=fila), self.assertRaises(ValueError):
                parametros(matriz=(fila, *MATRIZ[1:]))
        with self.assertRaises(ValueError):
            parametros(matriz=MATRIZ[:3])

    def test_estado_ingresos_y_separador_decimal(self):
        with self.assertRaises(ValueError):
            parametros(inicial="Roto")
        with self.assertRaises(ValueError):
            parametros(ingresos=("", "12", "40", "0"))
        with self.assertRaises(ValueError):
            parametros(ingresos=INGRESOS[:3])
        p = parametros(semilla=str(MODULO_RND - 1), costo=" 0,25 ", ingresos=("1.34", "1,35", "0", "4"))
        self.assertEqual((25, (134, 135, 0, 400)), (p.costo, p.ingresos))


class ModeloTest(unittest.TestCase):
    def test_regresion_excel_5000_semanas(self):
        resultados = simular(parametros())
        esperados = (
            (652, 4105150, 1564800, "508.07"),
            (833, 4015940, 1999200, "403.348"),
            (713, 4259710, 1711200, "509.702"),
            (533, 3791300, 1279200, "502.42"),
        )
        for resultado, (reemplazos, ingresos, costos, promedio) in zip(resultados, esperados):
            with self.subTest(politica=resultado.politica):
                fila = resultado.final
                self.assertEqual(fila.reemplazos, reemplazos)
                self.assertEqual(fila.ingresos_acumulados, ingresos * 100)
                self.assertEqual(fila.costos_acumulados, costos * 100)
                self.assertEqual(fila.promedio / 100, Fraction(promedio))
        self.assertEqual(mejores_politicas(resultados), ("C",))

    def test_traza_y_reproducibilidad_de_las_cuatro_politicas(self):
        resultados = simular(parametros(semanas="15"))
        por_politica = {r.politica: r for r in resultados}
        aleatorios = [f.entero_rnd for f in por_politica["A"].ventana]
        for r in resultados:
            self.assertEqual(aleatorios, [f.entero_rnd for f in r.ventana])
            for anterior, actual in zip(r.ventana, r.ventana[1:]):
                self.assertEqual(anterior.estado_siguiente, actual.observado)
                self.assertEqual(actual.neto_acumulado, anterior.neto_acumulado + actual.neto)
        self.assertEqual(aleatorios[0], 3378207)
        self.assertEqual(
            [next(f.semana for f in r.ventana if f.reemplaza) for r in resultados[:3]], [12, 7, 11]
        )
        a12 = por_politica["A"].ventana[11]
        self.assertEqual(a12.observado, Estado.REGULAR)
        self.assertEqual(a12.en_operacion, Estado.EXCELENTE)
        self.assertEqual(a12.observaciones_decision, 2)
        self.assertEqual(a12.observaciones_cierre, 0)
        self.assertEqual(a12.neto, -140_000)
        self.assertEqual(a12.estado_siguiente, Estado.EXCELENTE)
        self.assertTrue(por_politica["D"].final.reemplazos >= 1)
        self.assertEqual(resultados, simular(parametros(semanas="15")))

    def test_mala_se_reemplaza_en_la_primera_semana_con_d(self):
        r = simular_politica("D", parametros(semanas="1", inicial="Mala", costo="0"))
        self.assertTrue(r.final.reemplaza)
        self.assertEqual(r.final.en_operacion, Estado.EXCELENTE)
        self.assertEqual(r.final.costo, 0)

    def test_intervalos_saltan_probabilidades_cero_y_respetan_el_corte(self):
        limites = (0, 7_000_000_000, 10_000_000_000, 10_000_000_000)
        umbral = MODULO_RND * 7 // 10
        self.assertEqual(sortear_estado(umbral, limites), Estado.BUENA)
        self.assertEqual(sortear_estado(umbral + 1, limites), Estado.REGULAR)
        caso_determinista = (0, 0, 0, 10_000_000_000)
        self.assertEqual(sortear_estado(1, caso_determinista), Estado.MALA)
        self.assertEqual(sortear_estado(MODULO_RND - 1, caso_determinista), Estado.MALA)

    def test_c_se_puede_reemplazar_en_mala_al_completar_edad(self):
        determinista = (("0", "1", "0", "0"), ("0", "0", "1", "0"),
                        ("0", "0", "0", "1"), ("0", "0", "0", "1"))
        r = simular_politica("C", parametros(semanas="5", matriz=determinista))
        self.assertFalse(r.ventana[3].reemplaza)
        self.assertEqual(r.final.observado, Estado.MALA)
        self.assertTrue(r.final.reemplaza)
        self.assertEqual(r.final.edad_cierre, 1)

    def test_empate_y_costos_cero(self):
        resultados = simular(parametros(semanas="1", costo="0"))
        self.assertEqual(mejores_politicas(resultados), ("A", "B", "C", "D"))


class VolumenTest(unittest.TestCase):
    def test_100000_semanas_y_ventana_9000_a_9050(self):
        p = parametros(semanas="100000", primera_fila="9000", filas_visibles="51")
        for r in simular(p):
            with self.subTest(politica=r.politica):
                self.assertEqual([f.semana for f in r.ventana], list(range(9000, 9051)))
                self.assertEqual(r.final.semana, 100000)
                self.assertNotEqual(r.ventana[-1].neto_acumulado, r.final.neto_acumulado)

    def test_recorte_cerca_del_final_y_fila_cero(self):
        p = parametros(semanas="5", primera_fila="4", filas_visibles="1000")
        for r in simular(p):
            self.assertEqual([f.semana for f in r.ventana], [4, 5])
            self.assertIs(r.ventana[-1], r.final)
        p = parametros(semanas="1", primera_fila="0", filas_visibles="1")
        for r in simular(p):
            self.assertEqual([f.semana for f in r.ventana], [0])
            self.assertIsNone(r.ventana[0].entero_rnd)
            self.assertEqual(r.final.semana, 1)

    def test_ventana_maxima_retiene_solo_las_filas_pedidas(self):
        p = parametros(semanas="1001", primera_fila="1", filas_visibles="1000")
        for r in simular(p):
            self.assertEqual(len(r.ventana), 1000)
            self.assertEqual(r.ventana[-1].semana, 1000)
            self.assertEqual(r.final.semana, 1001)



class ControlCorridaTest(unittest.TestCase):
    def test_progreso_sin_cambiar_resultados(self):
        p = parametros(semanas="2001")
        pasos = []
        self.assertEqual(simular(p), simular(p, lambda pol, n: pasos.append((pol, n))))
        self.assertEqual(pasos, [(pol, n) for pol in "ABCD" for n in (2000, 2001)])

    def test_limite_millon(self):
        self.assertEqual(parametros(semanas="1000000").semanas, 1_000_000)

    def test_cancelacion(self):
        from concurrent.futures import CancelledError
        def detener(pol, semana):
            self.assertEqual((pol, semana), ("A", 2000))
            raise CancelledError()
        with self.assertRaises(CancelledError):
            simular(parametros(), detener)


if __name__ == "__main__":
    unittest.main()
