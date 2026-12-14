import unittest
from sim201.entradas import CAMPOS, INGRESOS, MATRIZ, leer_parametros
from sim201.modelo import simular


def corrida(inicial="Excelente", matriz=MATRIZ, **opciones):
    campos = {k: v for k, _, v in CAMPOS}
    campos["semanas"] = "40"
    return simular(leer_parametros(campos, inicial, INGRESOS, matriz, **opciones))


class PoliticasTest(unittest.TestCase):
    def test_validacion(self):
        for cambio in (dict(estados_a=()), dict(estados_a=("Otro",)), dict(estado_c="Otro")):
            with self.assertRaises(ValueError):
                corrida(**cambio)

    def test_a_semanas_separadas(self):
        matriz = (("0", "1", "0", "0"), ("1", "0", "0", "0"), *MATRIZ[2:])
        a = corrida(matriz=matriz, estados_a=("Excelente", "Mala"))[0]
        self.assertEqual([f.observaciones_decision for f in a.ventana[:3]], [1, 1, 2])
        self.assertTrue(a.ventana[2].reemplaza)
        self.assertEqual(a.ventana[2].observaciones_cierre, 0)

    def test_c_recuerda_umbral_y_espera_edad(self):
        matriz = (("1", "0", "0", "0"),) * 4
        c = corrida("Regular", matriz, estado_c="Buena")[2]
        self.assertEqual([f.semana for f in c.ventana if f.reemplaza], [5])
        otro = corrida("Regular", matriz, estado_c="Mala")[2]
        self.assertFalse(any(f.reemplaza for f in otro.ventana))

    def test_independencia(self):
        base = corrida()
        for indice, cambio in [(0, corrida(estados_a=("Excelente",))), (2, corrida(estado_c="Excelente"))]:
            self.assertEqual([i for i in range(4) if cambio[i] != base[i]], [indice])
