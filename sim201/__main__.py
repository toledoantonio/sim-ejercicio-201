"""Interfaz del simulador. Ejecutar con python -m sim201."""
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from tkinter import messagebox, ttk

from .entradas import CAMPOS, INGRESOS, MATRIZ, leer_parametros
from .modelo import ESTADOS, MAX_FILAS_VISIBLES, MAX_SEMANAS, MODULO_RND, POLITICAS, Fila, mejores_politicas, simular

COLUMNAS = (
    ("Semana", 75), ("Condición observada", 135), ("Edad inicial", 84), ("Obs. R/M", 80),
    ("Decisión", 98), ("Condición operativa", 131), ("RND", 119), ("Condición siguiente", 130),
    ("Edad final", 75), ("Obs. R/M final", 92), ("N.º máquina", 90), ("Ingreso", 115),
    ("Costo", 115), ("Neto", 115), ("Ingresos acum.", 145), ("Costos acum.", 145),
    ("Reemplazos acum.", 125), ("Neto acum.", 145), ("Neto por semana", 126),
)


def dinero(centavos):
    valor = Decimal(centavos.numerator) / Decimal(centavos.denominator * 100)
    return "$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def valores_fila(fila: Fila):
    estado = lambda valor: ESTADOS[valor] if valor is not None else "—"
    rnd = "—" if fila.entero_rnd is None else f"{fila.entero_rnd / MODULO_RND:.12f}"
    decision = "Inicio" if fila.semana == 0 else ("Reemplazar" if fila.reemplaza else "Continuar")
    return (
        fila.semana, estado(fila.observado), fila.edad_inicial, fila.observaciones_decision,
        decision, estado(fila.en_operacion), rnd, estado(fila.estado_siguiente),
        fila.edad_cierre, fila.observaciones_cierre, fila.reemplazos + 1,
        dinero(fila.ingreso), dinero(fila.costo), dinero(fila.neto), dinero(fila.ingresos_acumulados),
        dinero(fila.costos_acumulados), fila.reemplazos, dinero(fila.neto_acumulado),
        dinero(fila.promedio) if fila.semana else "—",
    )


def crear_tabla(frame, columnas, alto, desplazable=False):
    ids = tuple(str(i) for i in range(len(columnas)))
    tabla = ttk.Treeview(frame, columns=ids, show="headings", height=alto, selectmode="browse")
    for id_col, (titulo, ancho) in zip(ids, columnas):
        tabla.heading(id_col, text=titulo)
        tabla.column(id_col, width=ancho, minwidth=60, anchor="center", stretch=not desplazable)
    tabla.grid(row=0, column=0, sticky="nsew")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    if desplazable:
        vertical = ttk.Scrollbar(frame, orient="vertical", command=tabla.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tabla.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    return tabla


class Aplicacion:
    def __init__(self, root):
        self.root = root
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.resultados = ()
        root.title("SIM 201 · Reemplazo de máquina")
        root.geometry("1200x770")
        root.minsize(900, 670)
        root.protocol("WM_DELETE_WINDOW", self.cerrar)

        estilo = ttk.Style(root)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("Title.TLabel", font=("TkDefaultFont", 17, "bold"), foreground="#163249")
        estilo.configure("Treeview", rowheight=24)
        estilo.configure("Treeview.Heading", font=("TkDefaultFont", 9, "bold"))

        cuerpo = ttk.Frame(root, padding=(16, 12))
        cuerpo.pack(fill="both", expand=True)
        ttk.Label(cuerpo, text="Reemplazo de máquina", style="Title.TLabel").pack(anchor="w")
        ttk.Label(cuerpo, text="Ejercicio 201 · Monte Carlo semanal").pack(anchor="w", pady=(0, 8))

        superior = ttk.Frame(cuerpo)
        superior.pack(fill="x")
        superior.columnconfigure(1, weight=1)
        entradas = ttk.LabelFrame(superior, text="Parámetros de la corrida", padding=8)
        entradas.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.campos = {}
        for i, (clave, etiqueta, defecto) in enumerate(CAMPOS):
            fila, columna = divmod(i, 2)
            variable = tk.StringVar(value=defecto)
            ttk.Label(entradas, text=etiqueta).grid(row=fila, column=columna * 2, sticky="w", padx=(0, 5))
            ttk.Entry(entradas, textvariable=variable, width=11).grid(
                row=fila, column=columna * 2 + 1, padx=(0, 12), pady=3, sticky="w"
            )
            self.campos[clave] = variable
        self.estado = tk.StringVar(value=ESTADOS[0])
        ttk.Label(entradas, text="Estado inicial").grid(row=4, column=0, sticky="w")
        ttk.Combobox(entradas, textvariable=self.estado, values=ESTADOS, width=12,
                     state="readonly").grid(row=4, column=1, sticky="w", pady=3)

        matriz = ttk.LabelFrame(superior, text="Transiciones e ingresos", padding=8)
        matriz.grid(row=0, column=1, sticky="nsew")
        ttk.Label(matriz, text="Desde / hacia").grid(row=0, column=0, padx=5)
        for i, nombre in enumerate((*ESTADOS, "Ingreso ($)"), 1):
            ttk.Label(matriz, text=nombre).grid(row=0, column=i, padx=5)
        self.ingresos = []
        self.matriz = []
        for i, (nombre, fila, ingreso) in enumerate(zip(ESTADOS, MATRIZ, INGRESOS), 1):
            ttk.Label(matriz, text=nombre).grid(row=i, column=0, sticky="w", padx=5)
            variables = [tk.StringVar(value=valor) for valor in (*fila, ingreso)]
            for col, variable in enumerate(variables, 1):
                ttk.Entry(matriz, textvariable=variable, width=9).grid(row=i, column=col, padx=4, pady=3)
            self.matriz.append(variables[:-1])
            self.ingresos.append(variables[-1])
        ttk.Label(matriz, text="Cada fila de probabilidades debe sumar 1.").grid(
            row=5, column=0, columnspan=6, sticky="w", padx=5
        )

        acciones = ttk.Frame(cuerpo)
        acciones.pack(fill="x", pady=8)
        self.boton = ttk.Button(acciones, text="Simular", command=self.iniciar)
        self.boton.pack(side="left")
        self.estado_corrida = tk.StringVar(
            value=f"Hasta {MAX_SEMANAS:,} semanas y {MAX_FILAS_VISIBLES:,} filas visibles por política."
            .replace(",", ".")
        )
        ttk.Label(acciones, textvariable=self.estado_corrida).pack(side="left", padx=12)

        resumen = ttk.LabelFrame(cuerpo, text="Comparación de políticas", padding=6)
        resumen.pack(fill="x", pady=(0, 8))
        self.resumen = crear_tabla(resumen, (
            ("Política", 69), ("Reemplazos", 90), ("Ingresos", 128), ("Costos", 128),
            ("Neto acumulado", 138), ("Neto por semana", 138),
        ), 4)
        self.resumen.tag_configure("mejor", background="#d7eee2")
        self.resumen.bind("<<TreeviewSelect>>", self.elegir_politica)
        self.ganadoras = tk.StringVar()
        ttk.Label(resumen, textvariable=self.ganadoras).grid(row=1, column=0, sticky="w", pady=(5, 0))

        visor = ttk.LabelFrame(cuerpo, text="Vector de estado", padding=6)
        visor.pack(fill="both", expand=True)
        controles = ttk.Frame(visor)
        controles.pack(fill="x", pady=(0, 5))
        ttk.Label(controles, text="Política").pack(side="left", padx=(0, 5))
        self.politica = tk.StringVar(value="A")
        selector = ttk.Combobox(controles, textvariable=self.politica, values=tuple(POLITICAS),
                               width=4, state="readonly")
        selector.pack(side="left")
        selector.bind("<<ComboboxSelected>>", self.mostrar_vector)
        self.detalle = tk.StringVar(value="Ejecutá una corrida para mostrar el vector.")
        ttk.Label(controles, textvariable=self.detalle).pack(side="left", padx=8)

        marco_tabla = ttk.Frame(visor)
        marco_tabla.pack(fill="both", expand=True)
        self.vector = crear_tabla(marco_tabla, COLUMNAS, 10, desplazable=True)
        self.vector.tag_configure("reemplazo", background="#fff1d5")
        self.vector.tag_configure("final", background="#dcebf8")
        self.vector.tag_configure("par", background="#f3f7fa")
        ttk.Label(visor, text="Celeste identifica la fila final. Desplazá la tabla para ver los acumuladores.").pack(
            anchor="w", pady=(5, 0)
        )

    def iniciar(self):
        try:
            parametros = leer_parametros(
                {k: variable.get() for k, variable in self.campos.items()},
                self.estado.get(),
                [variable.get() for variable in self.ingresos],
                [[variable.get() for variable in fila] for fila in self.matriz],
            )
        except ValueError as error:
            messagebox.showerror("Revisá los parámetros", str(error), parent=self.root)
            return
        self.boton.state(["disabled"])
        self.estado_corrida.set("Simulando las cuatro políticas…")
        futuro = self.executor.submit(simular, parametros)
        self.root.after(40, self.comprobar, futuro, parametros.semilla)

    def comprobar(self, futuro, semilla):
        if not futuro.done():
            self.root.after(40, self.comprobar, futuro, semilla)
            return
        self.boton.state(["!disabled"])
        try:
            resultados = futuro.result()
        except Exception as error:
            self.estado_corrida.set("La corrida se interrumpió.")
            messagebox.showerror("Error de simulación", str(error), parent=self.root)
            return

        self.resultados = resultados
        mejores = mejores_politicas(resultados)
        self.resumen.delete(*self.resumen.get_children())
        for resultado in resultados:
            fila = resultado.final
            self.resumen.insert("", "end", iid=resultado.politica, values=(
                resultado.politica, fila.reemplazos, dinero(fila.ingresos_acumulados),
                dinero(fila.costos_acumulados), dinero(fila.neto_acumulado), dinero(fila.promedio),
            ), tags=("mejor",) if resultado.politica in mejores else ())
        texto = "Mayor promedio" if len(mejores) == 1 else "Empate en el mayor promedio"
        self.ganadoras.set(f"{texto} · {', '.join(mejores)}")
        semanas = f"{resultados[0].final.semana:,}".replace(",", ".")
        self.estado_corrida.set(f"{semanas} semanas por política · Semilla {semilla}")
        self.politica.set(mejores[0])
        self.resumen.selection_set(mejores[0])
        self.mostrar_vector()

    def elegir_politica(self, _evento):
        seleccion = self.resumen.selection()
        if seleccion and seleccion[0] != self.politica.get():
            self.politica.set(seleccion[0])
            self.mostrar_vector()

    def mostrar_vector(self, _evento=None):
        if not self.resultados:
            return
        politica = self.politica.get()
        resultado = next(r for r in self.resultados if r.politica == politica)
        ventana, final = resultado.ventana, resultado.final
        self.detalle.set(
            f"{POLITICAS[politica]}  Filas {ventana[0].semana} a {ventana[-1].semana}. Final {final.semana}."
        )
        self.vector.delete(*self.vector.get_children())
        filas = ventana if ventana[-1].semana == final.semana else (*ventana, final)
        for fila in filas:
            etiqueta = "par" if fila.semana % 2 == 0 else ""
            if fila.reemplaza:
                etiqueta = "reemplazo"
            if fila.semana == final.semana:
                etiqueta = "final"
            self.vector.insert("", "end", values=valores_fila(fila), tags=(etiqueta,) if etiqueta else ())
        self.vector.yview_moveto(0)
        self.vector.xview_moveto(0)

    def cerrar(self):
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main():
    root = tk.Tk()
    Aplicacion(root)
    root.mainloop()


if __name__ == "__main__":
    main()
