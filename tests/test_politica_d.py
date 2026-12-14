import unittest
from sim201.entradas import CAMPOS, INGRESOS, MATRIZ, leer_parametros
from sim201.modelo import ESTADOS, simular


class PoliticaDTest(unittest.TestCase):
    def preparar(self, inicial, objetivo):
        campos = {k: valor for k, _, valor in CAMPOS}
        campos["semanas"] = "20"
        return leer_parametros(campos, inicial, INGRESOS, MATRIZ, estado_d=objetivo)

    def test_igualdad_exacta(self):
        for inicial in ESTADOS:
            for objetivo in ESTADOS:
                with self.subTest(inicial=inicial, objetivo=objetivo):
                    d = simular(self.preparar(inicial, objetivo))[3]
                    self.assertEqual(d.ventana[0].reemplaza, inicial == objetivo)
                    self.assertEqual(ESTADOS[d.estado_d], objetivo)

    def test_otras_politicas(self):
        original = simular(self.preparar("Excelente", "Mala"))
        cambio = simular(self.preparar("Excelente", "Regular"))
        for a, b in zip(original[:3], cambio[:3]):
            self.assertEqual(a.ventana, b.ventana)
        self.assertNotEqual(original[3].ventana, cambio[3].ventana)

    def test_invalido(self):
        with self.assertRaises(ValueError):
            self.preparar("Excelente", "Otro")
