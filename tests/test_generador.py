import unittest
from dataclasses import replace
from sim201.entradas import configurar, elegir_semilla, METODOS, FORMAS
from sim201.modelo import Generador, simular
from test_simulacion import parametros


class TestGenerador(unittest.TestCase):
    def test_captura(self):
        gen = configurar(METODOS[1], FORMAS[0], "8192", "31")
        self.assertEqual((gen.a, gen.m, gen.periodo), (65541, 2147483648, 536870912))
        p = replace(parametros(), generador=gen, semilla=12345)
        for resultado in simular(p):
            self.assertEqual(resultado.ventana[0].entero_rnd, 12345 * 65541 % gen.m)

    def test_periodo_y_reproduccion(self):
        for forma in FORMAS:
            gen = configurar(METODOS[1], forma, "1", "6")
            seed = elegir_semilla("", gen)
            self.assertEqual(seed % 2, 1)
            p = replace(parametros(), generador=gen, semilla=seed, semanas=17)
            resultados = simular(p)
            self.assertEqual(resultados, simular(replace(p, semilla=elegir_semilla(str(seed), gen))))
            for resultado in resultados:
                xs = [f.entero_rnd for f in resultado.ventana]
                self.assertEqual(len(set(xs)), 16)
                self.assertEqual(xs[0], xs[-1])

    def test_limites(self):
        for k, g in [("1","3"), ("-1","4"), ("","31"), ("0","32"), ("0","2"), ("0","3.5")]:
            with self.assertRaises(ValueError):
                configurar(METODOS[1], FORMAS[0], k, g)
        gen = configurar(METODOS[1], FORMAS[1], "0", "3")
        for x in ("0","2","8","9","abc"):
            with self.assertRaises(ValueError):
                elegir_semilla(x, gen)
        self.assertEqual(elegir_semilla("2", Generador()), 2)
        self.assertTrue(0 < parametros(semilla="").semilla < Generador().m)
