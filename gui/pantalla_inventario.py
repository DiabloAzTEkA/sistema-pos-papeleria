import customtkinter as ctk
from tkinter import ttk
import database.crud_inventario as inventario

class PantallaInventario:
    def __init__(self, frame_padre):
        # frame_padre es el espacio en blanco del menu principal donde inyectaremos esta pantalla
        self.frame = ctk.CTkFrame(frame_padre, corner_radius=0, fg_color="transparent")
        self.frame.pack(fill="both", expand=True)
        
        # Titulo
        self.etiqueta_titulo = ctk.CTkLabel(self.frame, text="Gestión de Inventario", font=ctk.CTkFont(size=20, weight="bold"))
        self.etiqueta_titulo.pack(pady=(10, 20))
        
        # Estilo para la tabla (Treeview) para que combine con el tema oscuro
        estilo = ttk.Style()
        estilo.theme_use("default")
        estilo.configure("Treeview", 
                         background="#2b2b2b",
                         foreground="white",
                         rowheight=25,
                         fieldbackground="#2b2b2b",
                         borderwidth=0)
        estilo.map('Treeview', background=[('selected', '#1f538d')])
        estilo.configure("Treeview.Heading", 
                         background="#1f538d", 
                         foreground="white", 
                         relief="flat",
                         font=('Arial', 10, 'bold'))

        # Crear la tabla
        columnas = ("ID", "Descripcion", "Precio", "Stock", "Categoria", "Proveedor")
        self.tabla = ttk.Treeview(self.frame, columns=columnas, show="headings", height=15)
        
        # Definir los encabezados y anchos de columna
        self.tabla.heading("ID", text="ID")
        self.tabla.column("ID", width=50, anchor="center")
        
        self.tabla.heading("Descripcion", text="Descripción")
        self.tabla.column("Descripcion", width=250)
        
        self.tabla.heading("Precio", text="Precio Venta")
        self.tabla.column("Precio", width=100, anchor="center")
        
        self.tabla.heading("Stock", text="Stock Actual")
        self.tabla.column("Stock", width=100, anchor="center")
        
        self.tabla.heading("Categoria", text="Categoría")
        self.tabla.column("Categoria", width=120)
        
        self.tabla.heading("Proveedor", text="Proveedor")
        self.tabla.column("Proveedor", width=150)
        
        self.tabla.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Boton para actualizar datos
        self.boton_actualizar = ctk.CTkButton(self.frame, text="Actualizar Datos", command=self.cargar_datos)
        self.boton_actualizar.pack(pady=10)
        
        # Cargar los datos al iniciar la pantalla
        self.cargar_datos()

    def cargar_datos(self):
        # Limpiar la tabla antes de cargar nuevos datos
        for item in self.tabla.get_children():
            self.tabla.delete(item)
            
        # Obtener datos del backend
        productos = inventario.obtener_productos()
        
        # Insertar datos en la tabla
        if productos:
            for p in productos:
                # Los valores deben coincidir con el orden de las columnas
                valores = (p.id_producto, p.descripcion, f"${p.precio_venta:.2f}", p.stock_actual, p.nombre_categoria, p.nombre_empresa)
                self.tabla.insert("", "end", values=valores)    