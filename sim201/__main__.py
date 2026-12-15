"""Interfaz del simulador. Ejecutar con python -m sim201."""
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, CancelledError
from threading import Event
from time import perf_counter
from tkinter.font import Font
from decimal import Decimal
from fractions import Fraction
from tkinter import messagebox, ttk

from .entradas import METODOS, FORMAS, configurar, CAMPOS, INGRESOS, MATRIZ, leer_parametros
from .modelo import ESTADOS, MAX_FILAS_VISIBLES, MAX_SEMANAS, PYTHON, MULT, MIXTO, POLITICAS, Fila, mejores_politicas, simular

GRUPOS = (
    ("Tiempo", (("Semana", 75),)),
    ("Estado inicial", (("Condición observada", 135), ("Edad inicial", 84), ("Contador de observaciones", 200))),
    ("Política de reemplazo", (("Decisión", 98), ("Condición operativa", 131), ("N.º máquina", 90))),
    ("Transición de estado", (("RND condición siguiente", 170), ("Condición siguiente", 135))),
    ("Estado final", (("Edad final", 85), ("Contador de observaciones final", 235))),
    ("Resultado semanal", (("Ingreso", 115), ("Costo de reemplazo", 140), ("Neto", 115))),
    ("Acumuladores y contador", (("Ingresos", 145), ("Costos", 145), ("Reemplazos", 105), ("Neto", 145))),
    ("Estadísticas", (("Neto promedio semanal", 165), ("Ingreso promedio semanal", 205),
                     ("Costo promedio semanal", 195), ("% semanas con reemplazo", 205))),
)
COLUMNAS = tuple(col for _, grupo in GRUPOS for col in grupo)


def encabezado(frame, tabla, barra):
    fuente = Font(family="TkDefaultFont", size=9, weight="bold")
    alto = fuente.metrics("linespace") + 10
    lienzo = tk.Canvas(frame, height=alto, width=1, highlightthickness=0, bg="#eef3f7")
    lienzo.grid(row=0, column=0, sticky="ew", padx=2)
    x = indice = 0
    for i, (grupo, columnas) in enumerate(GRUPOS):
        inicio = x
        for nombre, ancho in columnas:
            ancho = max(ancho, fuente.measure(nombre) + 20, fuente.measure(grupo) + 16 if len(columnas)==1 else 0)
            tabla.column(str(indice), width=ancho)
            indice += 1
            x += ancho
        color = "#20445e" if i % 2 == 0 else "#32657b"
        lienzo.create_rectangle(inicio, 0, x, alto, fill=color, outline="")
        lienzo.create_text((inicio+x)/2, alto/2, text=grupo, fill="white", font=fuente)
    lienzo.configure(scrollregion=(0, 0, x, alto))
    lienzo.fuente = fuente

    def sincronizar(primero, ultimo):
        barra.set(primero, ultimo)
        lienzo.xview_moveto(primero)

    def bloquear_separador(evento):
        if tabla.identify_region(evento.x, evento.y) == "separator":
            return "break"

    tabla.bind("<ButtonPress-1>", bloquear_separador)
    tabla.bind("<Double-Button-1>", bloquear_separador)
    tabla.configure(xscrollcommand=sincronizar)


def dinero(centavos):
    valor = Decimal(centavos.numerator) / Decimal(centavos.denominator * 100)
    return "$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def estadisticas(fila: Fila):
    """Promedios desde la semana 1 hasta la fila actual, incluso si la ventana empieza después."""
    if not fila.semana:
        return ("—", "—", "—")
    return (
        dinero(Fraction(fila.ingresos_acumulados, fila.semana)),
        dinero(Fraction(fila.costos_acumulados, fila.semana)),
        f"{fila.reemplazos / fila.semana:.2%}".replace(".", ","),
    )


def valores_fila(fila: Fila, politica: str):
    mostrar_contador = politica in ("A", "C")
    estado = lambda valor: ESTADOS[valor] if valor is not None else "—"
    rnd = "—" if fila.rnd is None else f"{fila.rnd:.12f}"
    decision = "Inicio" if fila.semana == 0 else ("Reemplazar" if fila.reemplaza else "Continuar")
    return (
        fila.semana, estado(fila.observado), fila.edad_inicial, fila.observaciones_decision if mostrar_contador else "—",
        decision, estado(fila.en_operacion), fila.reemplazos + 1, rnd, estado(fila.estado_siguiente),
        fila.edad_cierre, fila.observaciones_cierre if mostrar_contador else "—",
        dinero(fila.ingreso), dinero(fila.costo), dinero(fila.neto), dinero(fila.ingresos_acumulados),
        dinero(fila.costos_acumulados), fila.reemplazos, dinero(fila.neto_acumulado),
        dinero(fila.promedio) if fila.semana else "—",
        *estadisticas(fila),
    )


def crear_tabla(frame, columnas, alto, desplazable=False):
    ids = tuple(str(i) for i in range(len(columnas)))
    tabla = ttk.Treeview(frame, columns=ids, show="headings", height=alto, selectmode="browse")
    for id_col, (titulo, ancho) in zip(ids, columnas):
        tabla.heading(id_col, text=titulo)
        tabla.column(id_col, width=ancho, minwidth=60, anchor="center", stretch=not desplazable)
    tabla.grid(row=int(desplazable), column=0, sticky="nsew")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(int(desplazable), weight=1)
    if desplazable:
        vertical = ttk.Scrollbar(frame, orient="vertical", command=tabla.yview)
        vertical.grid(row=1, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tabla.xview)
        horizontal.grid(row=2, column=0, sticky="ew")
        tabla.configure(yscrollcommand=vertical.set)
        encabezado(frame, tabla, horizontal)
    return tabla


class Aplicacion:
    def __init__(self, root):
        self.root = root
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.resultados = ()
        root.title("SIM 201 · Reemplazo de máquina")
        root.geometry("1240x835")
        root.minsize(960, 720)
        root.protocol("WM_DELETE_WINDOW", self.cerrar)

        estilo = ttk.Style(root)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("Title.TLabel", font=("TkDefaultFont", 17, "bold"), foreground="#163249")
        estilo.configure("Treeview", rowheight=24)
        estilo.configure("Treeview.Heading", font=("TkDefaultFont", 9, "bold"))

        cuerpo = ttk.Frame(root, padding=(16, 12))
        cuerpo.pack(fill="both", expand=True)
        ttk.Label(cuerpo, text="Reemplazo de Máquina", style="Title.TLabel").pack(anchor="w")
        ttk.Label(cuerpo, text="Ejercicio 201").pack(anchor="w", pady=(0, 8))

        configuracion = ttk.Frame(cuerpo)
        configuracion.pack(fill="x")
        superior = ttk.Frame(configuracion)
        superior.pack(fill="x")
        superior.columnconfigure(1, weight=1)
        entradas = ttk.LabelFrame(superior, text="Parámetros de la corrida", padding=8)
        entradas.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.campos = {}
        for i, (clave, etiqueta, defecto) in enumerate(CAMPOS[:5]):
            fila, columna = divmod(i, 2)
            variable = tk.StringVar(value=defecto)
            ttk.Label(entradas, text=etiqueta).grid(row=fila, column=columna * 2, sticky="w", padx=(0, 5))
            ttk.Entry(entradas, textvariable=variable, width=11).grid(
                row=fila, column=columna * 2 + 1, padx=(0, 12), pady=3, sticky="w"
            )
            self.campos[clave] = variable
        self.estado = tk.StringVar(value=ESTADOS[0])
        ttk.Label(entradas, text="Estado inicial").grid(row=2, column=2, sticky="w")
        ttk.Combobox(entradas, textvariable=self.estado, values=ESTADOS, width=12,
                     state="readonly").grid(row=2, column=3, sticky="w", pady=3)
        matriz = ttk.LabelFrame(superior, text="Transiciones e ingresos", padding=8)
        matriz.grid(row=0, column=1, sticky="nsew")
        ttk.Label(matriz, text="Desde / hacia").grid(row=0, column=0, padx=5)
        for i, nombre in enumerate((*ESTADOS, "Ingreso ($)"), 1):
            ttk.Label(matriz, text=nombre).grid(row=0, column=i, padx=(21, 5) if i > len(ESTADOS) else 5)
        self.ingresos = []
        self.matriz = []
        for i, (nombre, fila, ingreso) in enumerate(zip(ESTADOS, MATRIZ, INGRESOS), 1):
            ttk.Label(matriz, text=nombre).grid(row=i, column=0, sticky="w", padx=5)
            variables = [tk.StringVar(value=valor) for valor in (*fila, ingreso)]
            for col, variable in enumerate(variables, 1):
                ttk.Entry(matriz, textvariable=variable, width=9).grid(row=i, column=col, padx=(20, 4) if col > len(ESTADOS) else 4, pady=3)
            self.matriz.append(variables[:-1])
            self.ingresos.append(variables[-1])
        ttk.Label(matriz, text="Cada fila de probabilidades debe sumar 1.").grid(
            row=5, column=0, columnspan=6, sticky="w", padx=5
        )

        panel = ttk.LabelFrame(superior, text="Generación de números pseudoaleatorios", padding=5)
        metodo_fila = ttk.Frame(panel)
        metodo_fila.grid(row=0, column=0, sticky="w")
        ajustes = ttk.Frame(panel)
        ajustes.grid(row=1, column=0, sticky="w", pady=4)
        self.opciones = [tk.StringVar(value=v) for v in (METODOS[0], FORMAS[0], "8192", "31", "1")]
        self.editores = []
        self.etiquetas = []
        self.forma_mult = FORMAS[0]
        for i, (nombre, variable, ancho) in enumerate(zip(
                ("Método", "Forma de a", "k", "g", "c"), self.opciones, (29, 9, 10, 4, 10))):
            fila_panel = metodo_fila if i == 0 else ajustes
            self.etiquetas.append(ttk.Label(fila_panel, text=nombre))
            self.etiquetas[-1].grid(row=0, column=2*i, padx=4)
            if i < 2:
                widget = ttk.Combobox(fila_panel, values=(METODOS, FORMAS)[i], state="readonly",
                                      textvariable=variable, width=ancho)
            else:
                widget = ttk.Entry(fila_panel, textvariable=variable, width=ancho)
            widget.grid(row=0, column=2*i+1, padx=(0, 8))
            self.editores.append(widget)
            variable.trace_add("write", self.actualizar_generador)
        ttk.Label(metodo_fila, text="Semilla vacía = automática").grid(row=0, column=2)
        self.info = tk.StringVar()
        ttk.Label(panel, textvariable=self.info, foreground="#20445e", wraplength=520).grid(
            row=2, column=0, sticky="w", padx=4, pady=(4, 0))
        self.actualizar_generador()

        def ubicar_generador(evento):
            # Reservar espacio para los tres métodos, incluso cuando Python oculta campos.
            minimo = entradas.winfo_reqwidth() + matriz.winfo_reqwidth() + 24 + max(550, panel.winfo_reqwidth())
            lateral = evento.width >= minimo
            if panel.grid_info().get("column") == (2 if lateral else 0):
                return
            superior.columnconfigure(1, weight=0 if lateral else 1)
            superior.columnconfigure(2, weight=1 if lateral else 0)
            if lateral:
                panel.grid(row=0, column=2, columnspan=1, sticky="nsew", padx=(12, 0), pady=0)
            else:
                panel.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=(5, 0))

        superior.bind("<Configure>", ubicar_generador)

        self.crear_politicas(configuracion)
        acciones = ttk.Frame(cuerpo)
        acciones.pack(fill="x", pady=8)
        def alternar():
            if configuracion.winfo_manager():
                configuracion.pack_forget()
                plegar.configure(text="Mostrar parámetros")
            else:
                configuracion.pack(fill="x", before=acciones)
                plegar.configure(text="Ocultar parámetros")

        plegar = ttk.Button(acciones, text="Ocultar parámetros", command=alternar)
        plegar.pack(side="right")
        self.boton = ttk.Button(acciones, text="Simular", command=self.iniciar)
        self.boton.pack(side="left")
        self.restaurar = ttk.Button(acciones, text="Restaurar valores del enunciado",
                                    command=self.restaurar_valores)
        self.restaurar.pack(side="left", padx=(5, 0))
        self.cancelado = Event()
        self.cancelar = ttk.Button(acciones, text="Cancelar", command=self.cancelado.set, state="disabled")
        self.cancelar.pack(side="left", padx=5)
        self.barra = ttk.Progressbar(acciones, length=140)
        self.barra.pack(side="left")
        self.estado_corrida = tk.StringVar(
            value=f"Hasta {MAX_SEMANAS:,} semanas y {MAX_FILAS_VISIBLES:,} filas visibles por política."
            .replace(",", ".")
        )
        mensaje = ttk.Label(acciones, textvariable=self.estado_corrida)
        mensaje.pack(side="left", fill="x", expand=True, padx=8)
        mensaje.bind("<Configure>", lambda e: mensaje.configure(wraplength=max(100, e.width - 4)))

        resumen = ttk.LabelFrame(cuerpo, text="Comparación de políticas", padding=6)
        resumen.pack(fill="x", pady=(0, 8))
        self.resumen = crear_tabla(resumen, (
            ("Política", 69), ("Reemplazos", 90), ("Ingresos", 128), ("Costos", 128),
            ("Neto acumulado", 138), ("Neto por semana", 138),
            ("Ingreso/semana", 130), ("Costo/semana", 120), ("% sem. con reemplazo", 174),
        ), 4)
        desplazamiento = ttk.Scrollbar(resumen, orient="horizontal", command=self.resumen.xview)
        desplazamiento.grid(row=1, column=0, sticky="ew")
        self.resumen.configure(xscrollcommand=desplazamiento.set)
        self.resumen.tag_configure("mejor", background="#d7eee2")
        self.resumen.bind("<<TreeviewSelect>>", self.elegir_politica)
        self.ganadoras = tk.StringVar()
        ttk.Label(resumen, textvariable=self.ganadoras).grid(row=2, column=0, sticky="w", pady=(5, 0))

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

        # Guardar los valores de arranque para no duplicar los parámetros por defecto.
        variables = (
            *self.campos.values(), self.estado, *self.ingresos,
            *(v for fila in self.matriz for v in fila), *self.opciones,
            *self.estados_a.values(), self.estado_c, self.estado_d,
            self.politica, self.detalle, self.estado_corrida, self.ganadoras,
        )
        self.valores_iniciales = [(v, v.get()) for v in variables]

    def restaurar_valores(self):
        self.resultados = ()
        self.forma_mult = FORMAS[0]
        for variable, valor in self.valores_iniciales:
            variable.set(valor)
        self.editores[1].configure(values=FORMAS, state="readonly")
        self.barra["value"] = 0
        self.cancelado.clear()
        for tabla in (self.resumen, self.vector):
            tabla.delete(*tabla.get_children())
            tabla.xview_moveto(0)

    def crear_politicas(self, cuerpo):
        tabla = ttk.LabelFrame(cuerpo, text="Políticas de reemplazo", padding=(8, 3))
        tabla.pack(fill="x", pady=(4, 0))
        for col, titulo in ((0, "Política"), (1, "Parámetro numérico"), (4, "Condición de estado")):
            ttk.Label(tabla, text=titulo, font="TkHeadingFont").grid(
                row=0, column=col, columnspan=3 if col == 1 else 1, sticky="w", padx=(0, 24))
        ttk.Separator(tabla).grid(row=1, column=0, columnspan=5, sticky="ew", pady=2)
        for fila, politica in enumerate(POLITICAS, 2):
            ttk.Label(tabla, text=politica).grid(row=fila, column=0, sticky="w")
        etiquetas = ("Observaciones", "Intervalo", "Edad mínima")
        for fila, ((clave, _, defecto), nombre) in enumerate(zip(CAMPOS[5:], etiquetas), 2):
            self.campos[clave] = tk.StringVar(value=defecto)
            ttk.Label(tabla, text=nombre).grid(row=fila, column=1, sticky="w")
            ttk.Entry(tabla, textvariable=self.campos[clave], width=9).grid(
                row=fila, column=2, padx=8, pady=1)
            ttk.Label(tabla, text="semanas").grid(row=fila, column=3, padx=(0, 30))
        ttk.Label(tabla, text="—").grid(row=5, column=1, sticky="w")
        opciones = ttk.Frame(tabla)
        opciones.grid(row=2, column=4, sticky="w")
        self.estados_a = {}
        for nombre in ESTADOS:
            activo = tk.BooleanVar(value=nombre in ("Regular", "Mala"))
            self.estados_a[nombre] = activo
            ttk.Checkbutton(opciones, text=nombre, variable=activo).pack(side="left", padx=(0, 12))
        ttk.Label(tabla, text="Independientemente del estado").grid(row=3, column=4, sticky="w")
        self.estado_c = tk.StringVar(value="Regular")
        self.estado_d = tk.StringVar(value="Mala")
        for fila, variable, texto in ((4, self.estado_c, "Umbral alcanzado o superado"),
                                      (5, self.estado_d, "Estado exacto")):
            grupo = ttk.Frame(tabla)
            grupo.grid(row=fila, column=4, sticky="w", pady=1)
            ttk.Combobox(grupo, textvariable=variable, values=ESTADOS, width=12,
                         state="readonly").pack(side="left")
            ttk.Label(grupo, text=texto).pack(side="left", padx=10)

    def generador(self):
        return configurar(*(variable.get() for variable in self.opciones))

    def actualizar_generador(self, *_):
        metodo = self.opciones[0].get()
        for i in range(1, 5):
            visible = metodo != PYTHON and (i != 4 or metodo == MIXTO)
            for widget in (self.etiquetas[i], self.editores[i]):
                widget.grid() if visible else widget.grid_remove()
        if metodo == PYTHON:
            self.info.set("random.Random(semilla).random()   |   0 <= RND < 1   |   Semilla de 0 a 2147483647")
            return
        mixto = metodo == MIXTO
        if mixto and self.opciones[1].get() != "1 + 4k":
            self.forma_mult = self.opciones[1].get()
            self.editores[1].configure(values=("1 + 4k",), state="disabled")
            self.opciones[1].set("1 + 4k")
        elif not mixto and self.opciones[1].get() not in FORMAS:
            self.editores[1].configure(values=FORMAS, state="readonly")
            self.opciones[1].set(self.forma_mult)
        try:
            gen = self.generador()
        except ValueError as error:
            self.info.set(str(error))
            return
        regla = "c impar, 0 <= X0 < m" if mixto else "X0 impar, 0 < X0 < m"
        suma = " + c" if mixto else ""
        self.info.set(f"X[n+1] = (a * X[n]{suma}) mod m    RND = X[n+1] / m    "
                      f"a = {gen.a}    m = 2^g = {gen.m}    Período = {gen.periodo}    {regla}")

    def iniciar(self):
        try:
            parametros = leer_parametros(
                {k: variable.get() for k, variable in self.campos.items()},
                self.estado.get(),
                [variable.get() for variable in self.ingresos],
                [[variable.get() for variable in fila] for fila in self.matriz],
                self.generador(),
                estado_d=self.estado_d.get(),
                estados_a=tuple(e for e, activo in self.estados_a.items() if activo.get()),
                estado_c=self.estado_c.get(),
            )
        except ValueError as error:
            messagebox.showerror("Revisá los parámetros", str(error), parent=self.root)
            return
        periodo = parametros.generador.periodo
        if periodo is not None and parametros.semanas > periodo and not messagebox.askyesno(
                "Repetición de la secuencia",
                f"El período es de {periodo} semanas. La secuencia se repetirá. ¿Continuar?",
                parent=self.root):
            return
        self.boton.state(["disabled"])
        self.restaurar.state(["disabled"])
        self.estado_corrida.set("Simulando las cuatro políticas…")
        self.cancelado.clear()
        self.cancelar.state(["!disabled"])
        self.inicio = perf_counter()
        self.total = parametros.semanas * len(POLITICAS)
        self.avance = ("A", 0)
        self.barra["value"] = 0

        def informar(politica, semana):
            if self.cancelado.is_set():
                raise CancelledError()
            hechas = tuple(POLITICAS).index(politica) * parametros.semanas + semana
            self.avance = (politica, hechas)

        futuro = self.executor.submit(simular, parametros, informar)
        self.root.after(40, self.comprobar, futuro, parametros.semilla)

    def comprobar(self, futuro, semilla):
        segundos = perf_counter() - self.inicio
        if not futuro.done():
            politica, hechas = self.avance
            porcentaje = 100 * hechas / self.total
            self.barra["value"] = porcentaje
            cantidad = f"{hechas:,} / {self.total:,}".replace(",", ".")
            self.estado_corrida.set(f"Política {politica} · {int(porcentaje)} % · {cantidad} semanas · {segundos:.1f} s")
            self.root.after(40, self.comprobar, futuro, semilla)
            return
        self.boton.state(["!disabled"])
        self.restaurar.state(["!disabled"])
        self.cancelar.state(["disabled"])
        try:
            resultados = futuro.result()
            if self.cancelado.is_set():
                raise CancelledError()
        except CancelledError:
            self.barra["value"] = 0
            previo = " Se conserva la corrida anterior." if self.resultados else ""
            self.estado_corrida.set(f"Cancelada a los {segundos:.2f} s.{previo}")
            return
        except Exception as error:
            self.estado_corrida.set("La corrida se interrumpió.")
            messagebox.showerror("Error de simulación", str(error), parent=self.root)
            return

        self.barra["value"] = 100
        self.resultados = resultados
        mejores = mejores_politicas(resultados)
        self.resumen.delete(*self.resumen.get_children())
        for resultado in resultados:
            fila = resultado.final
            self.resumen.insert("", "end", iid=resultado.politica, values=(
                resultado.politica, fila.reemplazos, dinero(fila.ingresos_acumulados),
                dinero(fila.costos_acumulados), dinero(fila.neto_acumulado), dinero(fila.promedio),
                *estadisticas(fila),
            ), tags=("mejor",) if resultado.politica in mejores else ())
        texto = "Mayor promedio" if len(mejores) == 1 else "Empate en el mayor promedio"
        gen = resultados[0].generador
        detalles = "" if gen.nombre == PYTHON else f"   a = {gen.a}   m = {gen.m}   c = {gen.c}"
        self.ganadoras.set(f"{texto} · {', '.join(mejores)}     |     {gen.nombre}     "
                           f"Semilla {semilla}{detalles}")
        semanas = f"{resultados[0].final.semana:,}".replace(",", ".")
        self.estado_corrida.set(f"{semanas} semanas por política · Semilla {semilla} · {segundos:.2f} s")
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
        descripcion = resultado.descripcion
        self.detalle.set(
            f"{descripcion}  Filas {ventana[0].semana} a {ventana[-1].semana}. Final {final.semana}."
        )
        self.vector.delete(*self.vector.get_children())
        filas = ventana if ventana[-1].semana == final.semana else (*ventana, final)
        for fila in filas:
            etiqueta = "par" if fila.semana % 2 == 0 else ""
            if fila.reemplaza:
                etiqueta = "reemplazo"
            if fila.semana == final.semana:
                etiqueta = "final"
            self.vector.insert("", "end", values=valores_fila(fila, politica), tags=(etiqueta,) if etiqueta else ())
        self.vector.yview_moveto(0)
        self.vector.xview_moveto(0)

    def cerrar(self):
        self.cancelado.set()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def main():
    root = tk.Tk()
    Aplicacion(root)
    root.mainloop()


if __name__ == "__main__":
    main()
