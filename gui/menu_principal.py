import customtkinter as ctk
from gui.pantalla_inventario import PantallaInventario
from gui.pantalla_ventas import PantallaVentas

class MenuPrincipal:
    def __init__(self, datos_usuario):
        # Guardamos los datos del usuario que inicio sesion (id, nombre, rol)
        self.usuario_actual = datos_usuario
        
        self.ventana = ctk.CTk()
        self.ventana.title("Sistema POS - Panel de Control")
        self.ventana.geometry("1000x600")
        self.ventana.eval('tk::PlaceWindow . center')
        
        # Configuracion del grid (division de la pantalla)
        self.ventana.grid_rowconfigure(0, weight=1)
        self.ventana.grid_columnconfigure(1, weight=1) # La columna 1 (contenido) se expandira
        
        self.frame_sidebar = ctk.CTkFrame(self.ventana, width=200, corner_radius=0)
        self.frame_sidebar.grid(row=0, column=0, sticky="nsew")
        self.frame_sidebar.grid_rowconfigure(6, weight=1) # Empuja el boton de salir hacia abajo
        
        self.etiqueta_logo = ctk.CTkLabel(self.frame_sidebar, text="SISTEMA POS", font=ctk.CTkFont(size=20, weight="bold"))
        self.etiqueta_logo.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        texto_usuario = f"Usuario: {self.usuario_actual.nombre_completo}\nRol: {self.usuario_actual.rol}"
        self.etiqueta_usuario = ctk.CTkLabel(self.frame_sidebar, text=texto_usuario, font=ctk.CTkFont(size=12))
        self.etiqueta_usuario.grid(row=1, column=0, padx=20, pady=(0, 20))
        
        self.boton_ventas = ctk.CTkButton(self.frame_sidebar, text="Punto de Venta", command=self.abrir_ventas)
        self.boton_ventas.grid(row=2, column=0, padx=20, pady=10)
        
        self.boton_productos = ctk.CTkButton(self.frame_sidebar, text="Inventario", command=self.abrir_productos)
        self.boton_productos.grid(row=3, column=0, padx=20, pady=10)
        
        self.boton_graficas = ctk.CTkButton(self.frame_sidebar, text="Dashboard / Ganancias", command=self.abrir_graficas)
        self.boton_graficas.grid(row=4, column=0, padx=20, pady=10)
        
       # Boton para cerrar sesion (regresar al login)
        self.boton_cerrar_sesion = ctk.CTkButton(self.frame_sidebar, text="Cerrar Sesión", fg_color="#f57c00", hover_color="#e65100", command=self.cerrar_sesion)
        self.boton_cerrar_sesion.grid(row=5, column=0, padx=20, pady=(10, 5), sticky="s")
        
        # Boton para salir del programa por completo
        self.boton_salir_programa = ctk.CTkButton(self.frame_sidebar, text="Salir del Programa", fg_color="#d32f2f", hover_color="#b71c1c", command=self.salir_programa)
        self.boton_salir_programa.grid(row=6, column=0, padx=20, pady=(5, 20), sticky="s")
        
        
        self.frame_contenido = ctk.CTkFrame(self.ventana, corner_radius=10)
        self.frame_contenido.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        self.etiqueta_bienvenida = ctk.CTkLabel(self.frame_contenido, text="Bienvenido al Panel de Control", font=ctk.CTkFont(size=24, weight="bold"))
        self.etiqueta_bienvenida.pack(expand=True)

    def abrir_ventas(self):
    # 1. Limpiar el area de contenido
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

    # 2. Instanciar la pantalla de ventas pasándole el usuario actual
        PantallaVentas(self.frame_contenido, self.usuario_actual)
        
    def abrir_productos(self):
    # 1. Limpiar el area de contenido principal (destruir lo que haya actualmente)
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

    # 2. Instanciar la pantalla de inventario dentro del frame de contenido
        PantallaInventario(self.frame_contenido)
        
    def abrir_graficas(self):
        print("Cargando modulo de graficas...")

    def cerrar_sesion(self):
        # 1. Destruimos la ventana principal actual
        self.ventana.destroy()
        
        # 2. Importamos la ventana de login de forma local para evitar errores de importacion circular
        from gui.login import VentanaLogin
        
        # 3. Instanciamos y ejecutamos el login nuevamente
        login = VentanaLogin()
        login.ejecutar()

    def salir_programa(self):
        # Destruye la ventana y termina el proceso de Python
        self.ventana.destroy()
        print("Sistema cerrado correctamente.")

    def ejecutar(self):
        self.ventana.mainloop()



