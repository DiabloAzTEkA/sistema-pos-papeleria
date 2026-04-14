import customtkinter as ctk
from tkinter import ttk, messagebox
import database.crud_inventario as inventario

# --- NUEVA LIBRERÍA PARA MENÚS DESPLEGABLES PROFESIONALES ---
from CTkScrollableDropdown import *

class PantallaInventario:
    def __init__(self, frame_padre):
        self.id_seleccionado = None
        self.dict_categorias = {}
        self.dict_proveedores = {}
        
        # Variables para almacenar nuestros nuevos menús inteligentes
        self.menu_cat = None
        self.menu_prov = None
        
        self.frame = ctk.CTkFrame(frame_padre, corner_radius=0, fg_color="transparent")
        self.frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(self.frame, text="Gestión de Inventario", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)

        self.contenedor = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.contenedor.pack(fill="both", expand=True, padx=20, pady=5)
        
        # ==========================================
        # --- LADO IZQUIERDO: FORMULARIO ---
        # ==========================================
        self.frame_form = ctk.CTkFrame(self.contenedor, width=350)
        self.frame_form.pack(side="left", fill="y", padx=(0, 20))
        
        ctk.CTkLabel(self.frame_form, text="Datos del Artículo", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=2, pady=(15, 10))
        
        # --- FILA 1 y 2: Código y Servicio ---
        ctk.CTkLabel(self.frame_form, text="Código de Barras:").grid(row=1, column=0, padx=10, sticky="w")
        self.entrada_codigo = ctk.CTkEntry(self.frame_form, width=140)
        self.entrada_codigo.grid(row=2, column=0, padx=10, pady=(0, 10))
        
        self.check_servicio = ctk.CTkCheckBox(self.frame_form, text="Es Servicio")
        self.check_servicio.grid(row=2, column=1, padx=10, pady=(0, 10), sticky="w")
        
        # --- FILA 3 y 4: Descripción ---
        ctk.CTkLabel(self.frame_form, text="Descripción del Artículo:").grid(row=3, column=0, padx=10, sticky="w")
        self.entrada_desc = ctk.CTkEntry(self.frame_form, width=300)
        self.entrada_desc.grid(row=4, column=0, columnspan=2, padx=10, pady=(0, 10))
        
        # --- FILA 5 y 6: Precios ---
        ctk.CTkLabel(self.frame_form, text="Precio Compra ($):").grid(row=5, column=0, padx=10, sticky="w")
        ctk.CTkLabel(self.frame_form, text="Precio Venta ($):").grid(row=5, column=1, padx=10, sticky="w")
        self.entrada_compra = ctk.CTkEntry(self.frame_form, width=140)
        self.entrada_compra.grid(row=6, column=0, padx=10, pady=(0, 10))
        self.entrada_venta = ctk.CTkEntry(self.frame_form, width=140)
        self.entrada_venta.grid(row=6, column=1, padx=10, pady=(0, 10))
        
        # --- FILA 7 y 8: Stocks ---
        ctk.CTkLabel(self.frame_form, text="Stock Actual:").grid(row=7, column=0, padx=10, sticky="w")
        ctk.CTkLabel(self.frame_form, text="Stock Mínimo:").grid(row=7, column=1, padx=10, sticky="w")
        self.entrada_stock = ctk.CTkEntry(self.frame_form, width=140)
        self.entrada_stock.grid(row=8, column=0, padx=10, pady=(0, 10))
        self.entrada_minimo = ctk.CTkEntry(self.frame_form, width=140)
        self.entrada_minimo.grid(row=8, column=1, padx=10, pady=(0, 10))
        
        # --- FILA 9 y 10: Comboboxes Base ---
        ctk.CTkLabel(self.frame_form, text="Categoría:").grid(row=9, column=0, padx=10, sticky="w")
        ctk.CTkLabel(self.frame_form, text="Proveedor:").grid(row=9, column=1, padx=10, sticky="w")
        
        # Creamos los combobox estándar (la librería nueva los envolverá después)
        self.combo_cat = ctk.CTkComboBox(self.frame_form, width=140)
        self.combo_cat.grid(row=10, column=0, padx=10, pady=(0, 10))
        
        self.combo_prov = ctk.CTkComboBox(self.frame_form, width=140)
        self.combo_prov.grid(row=10, column=1, padx=10, pady=(0, 10))
        
        # --- BOTONES DE ACCIÓN ---
        self.frame_botones = ctk.CTkFrame(self.frame_form, fg_color="transparent")
        self.frame_botones.grid(row=11, column=0, columnspan=2, pady=20)

        self.boton_guardar = ctk.CTkButton(self.frame_botones, text="Registrar", fg_color="#2e7d32", width=130, command=self.registrar)
        self.boton_guardar.grid(row=0, column=0, padx=5, pady=5)
        self.boton_limpiar = ctk.CTkButton(self.frame_botones, text="Limpiar", fg_color="gray", width=130, command=self.limpiar_formulario)
        self.boton_limpiar.grid(row=0, column=1, padx=5, pady=5)
        self.boton_actualizar = ctk.CTkButton(self.frame_botones, text="Actualizar", fg_color="#1976D2", state="disabled", width=130, command=self.modificar)
        self.boton_actualizar.grid(row=1, column=0, padx=5, pady=5)
        self.boton_eliminar = ctk.CTkButton(self.frame_botones, text="Eliminar", fg_color="#d32f2f", state="disabled", width=130, command=self.borrar)
        self.boton_eliminar.grid(row=1, column=1, padx=5, pady=5)

        # ==========================================
        # --- LADO DERECHO: TABLA ESTILIZADA ---
        # ==========================================
        self.frame_tabla = ctk.CTkFrame(self.contenedor)
        self.frame_tabla.pack(side="right", fill="both", expand=True)
        
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Treeview", background="#2b2b2b", foreground="white", rowheight=30, fieldbackground="#2b2b2b", borderwidth=0)
        estilo.map('Treeview', background=[('selected', '#1f538d')])
        estilo.configure("Treeview.Heading", background="#1f538d", foreground="white", relief="flat", font=('Arial', 9, 'bold'))
        
        columnas = ("ID", "Código", "Descripción", "Compra", "Venta", "Stock", "Min", "Categoría", "Proveedor")
        self.tabla = ttk.Treeview(self.frame_tabla, columns=columnas, show="headings")
        
        anchos = [40, 90, 180, 70, 70, 50, 50, 100, 100]
        for col, ancho in zip(columnas, anchos):
            self.tabla.heading(col, text=col)
            self.tabla.column(col, anchor="center", width=ancho)
        
        self.tabla.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabla.bind("<ButtonRelease-1>", self.seleccionar_fila)
        
        # Inicializamos dependencias
        self.cargar_catalogos()
        self.cargar_datos()

    # ==========================================
    # --- LÓGICA DE CATÁLOGOS CON SCROLL ---
    # ==========================================
    def cargar_catalogos(self):
        try:
            # 1. Obtener datos de BD
            cat_db = inventario.obtener_categorias()
            self.dict_categorias = {c[1]: c[0] for c in cat_db} if cat_db else {"Sin Categoría": 1}
            lista_categorias = list(self.dict_categorias.keys())

            prov_db = inventario.obtener_proveedores()
            self.dict_proveedores = {p[1]: p[0] for p in prov_db} if prov_db else {"Sin Proveedor": 1}
            lista_proveedores = list(self.dict_proveedores.keys())

            # 2. Configurar valor inicial si la caja está vacía
            if not self.combo_cat.get() and lista_categorias:
                self.combo_cat.set(lista_categorias[0])
            if not self.combo_prov.get() and lista_proveedores:
                self.combo_prov.set(lista_proveedores[0])

           # 3. Aplicar CTkScrollableDropdown (Magia Negra)
            if self.menu_cat is None:
                self.menu_cat = CTkScrollableDropdown(
                    self.combo_cat, 
                    values=lista_categorias, 
                    autocomplete=True, 
                    height=200, 
                    width=200,             
                    justify="left",        
                    frame_corner_radius=5
                )
            else:
                self.menu_cat.configure(values=lista_categorias)

            if self.menu_prov is None:
                self.menu_prov = CTkScrollableDropdown(
                    self.combo_prov, 
                    values=lista_proveedores, 
                    autocomplete=True, 
                    height=200, 
                    width=200,             
                    justify="left",        
                    frame_corner_radius=5
                )
            else:
                self.menu_prov.configure(values=lista_proveedores)

        except Exception as e:
            print(f"Error cargando catálogos: {e}")

    def obtener_o_crear_categoria(self):
        nombre = self.combo_cat.get().strip()
        if not nombre: return 1 
        if nombre in self.dict_categorias:
            return self.dict_categorias[nombre]
        
        nuevo_id = inventario.crear_categoria_retornar_id(nombre)
        self.cargar_catalogos() 
        return nuevo_id

    def obtener_o_crear_proveedor(self):
        nombre = self.combo_prov.get().strip()
        if not nombre: return 1
        return self.dict_proveedores.get(nombre, 1)

    # ==========================================
    # --- LÓGICA DE TABLA Y CRUD ---
    # ==========================================
    def cargar_datos(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
            
        productos = inventario.obtener_productos()
        if not productos: return

        for p in productos:
            self.tabla.insert("", "end", values=(p[0], p[1], p[2], f"${p[3]:.2f}", f"${p[4]:.2f}", p[5], p[6], p[7], p[8]))

    def limpiar_formulario(self):
        self.id_seleccionado = None
        self.entrada_codigo.delete(0, 'end')
        self.entrada_desc.delete(0, 'end')
        self.entrada_compra.delete(0, 'end')
        self.entrada_venta.delete(0, 'end')
        self.entrada_stock.delete(0, 'end')
        self.entrada_minimo.delete(0, 'end')
        self.check_servicio.deselect()
        
        self.cargar_catalogos()
        
        self.boton_guardar.configure(state="normal")
        self.boton_actualizar.configure(state="disabled")
        self.boton_eliminar.configure(state="disabled")
        self.frame.focus()

    def seleccionar_fila(self, event):
        item = self.tabla.focus()
        if not item: return
        valores = self.tabla.item(item, "values")
        if not valores: return
        
        self.limpiar_formulario()
        self.id_seleccionado = int(valores[0])
        
        self.entrada_codigo.insert(0, valores[1])
        self.entrada_desc.insert(0, valores[2])
        self.entrada_compra.insert(0, valores[3].replace('$', ''))
        self.entrada_venta.insert(0, valores[4].replace('$', ''))
        self.entrada_stock.insert(0, valores[5])
        self.entrada_minimo.insert(0, valores[6])
        
        if valores[7] in self.dict_categorias: self.combo_cat.set(valores[7])
        if valores[8] in self.dict_proveedores: self.combo_prov.set(valores[8])
        
        self.boton_guardar.configure(state="disabled")
        self.boton_actualizar.configure(state="normal")
        self.boton_eliminar.configure(state="normal")

    def registrar(self):
        try:
            id_cat = self.obtener_o_crear_categoria()
            id_prov = self.obtener_o_crear_proveedor()
            
            codigo = self.entrada_codigo.get()
            desc = self.entrada_desc.get()
            es_serv = 1 if self.check_servicio.get() else 0
            compra = float(self.entrada_compra.get())
            venta = float(self.entrada_venta.get())
            stock = float(self.entrada_stock.get())
            minimo = float(self.entrada_minimo.get())
            
            if not codigo or not desc:
                messagebox.showwarning("Atención", "Código y Descripción son obligatorios.")
                return
                
            inventario.crear_producto(codigo, desc, es_serv, compra, venta, stock, minimo, id_prov, id_cat)
            messagebox.showinfo("Éxito", "Producto registrado correctamente.")
            self.limpiar_formulario()
            self.frame.after(200, self.cargar_datos)
        except ValueError:
            messagebox.showerror("Error", "Verifica que los precios y stocks sean números.")

    def modificar(self):
        if not self.id_seleccionado: return
        try:
            id_cat = self.obtener_o_crear_categoria()
            id_prov = self.obtener_o_crear_proveedor()
            
            codigo = self.entrada_codigo.get()
            desc = self.entrada_desc.get()
            es_serv = 1 if self.check_servicio.get() else 0
            compra = float(self.entrada_compra.get())
            venta = float(self.entrada_venta.get())
            stock = float(self.entrada_stock.get())
            minimo = float(self.entrada_minimo.get())
            
            exito, msj = inventario.actualizar_producto(self.id_seleccionado, codigo, desc, es_serv, compra, venta, stock, minimo, id_prov, id_cat)
            if exito:
                messagebox.showinfo("Éxito", msj)
                self.limpiar_formulario()
                self.frame.after(200, self.cargar_datos)
            else:
                messagebox.showerror("Error", msj)
        except ValueError:
            messagebox.showerror("Error", "Verifica que los precios y stocks sean números válidos.")

    def borrar(self):
        if not self.id_seleccionado: return
        if messagebox.askyesno("Confirmar", "¿Eliminar el artículo seleccionado permanentemente?"):
            exito, msj = inventario.eliminar_producto(self.id_seleccionado)
            if exito:
                messagebox.showinfo("Éxito", msj)
                self.limpiar_formulario()
                self.frame.after(200, self.cargar_datos)
            else:
                messagebox.showerror("Bloqueo de Seguridad", msj)