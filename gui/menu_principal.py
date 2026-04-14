import customtkinter as ctk
from gui.pantalla_usuarios import PantallaUsuarios
from gui.pantalla_inventario import PantallaInventario
from gui.pantalla_ventas import PantallaVentas

class MenuPrincipal:
    def __init__(self, datos_usuario):
        # Guardamos los datos del usuario que inició sesión
        self.usuario_actual = datos_usuario
        
        self.ventana = ctk.CTk()
        self.ventana.title("Sistema POS - Papelería Pape")
        self.ventana.geometry("1280x720") # Tamaño base por si se minimiza
        
        # --- NUEVA LÍNEA: Maximizar la ventana nativamente en Windows
        self.ventana.after(0, lambda: self.ventana.state('zoomed'))
        
        # Configuración del grid: Columna 0 (Menú) no se expande, Columna 1 (Contenido) sí
        self.ventana.grid_rowconfigure(0, weight=1)
        self.ventana.grid_columnconfigure(1, weight=1) 
        
        self.frame_sidebar = ctk.CTkFrame(self.ventana, width=220, corner_radius=0)
        self.frame_sidebar.grid(row=0, column=0, sticky="nsew")
        
        # La fila 8 servirá como un "resorte" para empujar los botones de salir hasta abajo
        self.frame_sidebar.grid_rowconfigure(8, weight=1) 
        
        # Título y Usuario actual
        self.etiqueta_logo = ctk.CTkLabel(self.frame_sidebar, text="📦 PAPE POS", font=ctk.CTkFont(size=24, weight="bold"))
        self.etiqueta_logo.grid(row=0, column=0, padx=20, pady=(20, 5))
        
        texto_usuario = f"{self.usuario_actual.nombre_completo}\n({self.usuario_actual.rol})"
        self.etiqueta_usuario = ctk.CTkLabel(self.frame_sidebar, text=texto_usuario, font=ctk.CTkFont(size=12), text_color="gray")
        self.etiqueta_usuario.grid(row=1, column=0, padx=20, pady=(0, 20))

        # --- LÓGICA DE ROLES (RBAC) ---
        # Convertimos a minúsculas por seguridad
        rol = self.usuario_actual.rol.lower() 

        # 1. Módulos Operativos (Para TODOS los roles: Cajero, Encargado, Admin)
        self.boton_ventas = ctk.CTkButton(self.frame_sidebar, text="🛒 Punto de Venta", command=self.abrir_ventas)
        self.boton_ventas.grid(row=2, column=0, padx=20, pady=10)

        self.boton_clientes = ctk.CTkButton(self.frame_sidebar, text="👥 Clientes", command=self.abrir_clientes)
        self.boton_clientes.grid(row=3, column=0, padx=20, pady=10)

        # 2. Módulos de Existencias (Solo Encargado y Administrador)
        if rol in ['administrador', 'encargado']:
            self.boton_inventario = ctk.CTkButton(self.frame_sidebar, text="📋 Inventario", command=self.abrir_inventario)
            self.boton_inventario.grid(row=4, column=0, padx=20, pady=10)

            self.boton_mermas = ctk.CTkButton(self.frame_sidebar, text="📉 Mermas / Ajustes", command=self.abrir_mermas)
            self.boton_mermas.grid(row=5, column=0, padx=20, pady=10)

        # 3. Módulos Administrativos (ESTRICTAMENTE Solo Administrador)
        if rol == 'administrador':
            # Pequeña línea o texto separador visual
            self.separador = ctk.CTkLabel(self.frame_sidebar, text="— Administración —", font=ctk.CTkFont(size=11), text_color="gray")
            self.separador.grid(row=6, column=0, pady=(15, 0))

            self.boton_usuarios = ctk.CTkButton(self.frame_sidebar, text="🔑 Gestión Usuarios", command=self.abrir_usuarios)
            self.boton_usuarios.grid(row=7, column=0, padx=20, pady=10)

            self.boton_graficas = ctk.CTkButton(self.frame_sidebar, text="📊 Dashboard", fg_color="#1976D2", hover_color="#1565C0", command=self.abrir_graficas)
            self.boton_graficas.grid(row=8, column=0, padx=20, pady=10, sticky="n") # sticky="n" lo pega hacia arriba de la fila resorte

        # --- BOTONES DE SALIDA (Abajo del todo) ---
        self.boton_cerrar_sesion = ctk.CTkButton(self.frame_sidebar, text="Cerrar Sesión", fg_color="#f57c00", hover_color="#e65100", command=self.cerrar_sesion)
        self.boton_cerrar_sesion.grid(row=9, column=0, padx=20, pady=(10, 5), sticky="s")
        
        self.boton_salir_programa = ctk.CTkButton(self.frame_sidebar, text="Salir del Programa", fg_color="#d32f2f", hover_color="#b71c1c", command=self.salir_programa)
        self.boton_salir_programa.grid(row=10, column=0, padx=20, pady=(5, 20), sticky="s")

        self.frame_contenido = ctk.CTkFrame(self.ventana, corner_radius=10)
        self.frame_contenido.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        # Mensaje de bienvenida por defecto
        self.mostrar_bienvenida()

    # --- FUNCIONES AUXILIARES ---
    def limpiar_contenido(self):
        """Destruye todos los widgets dentro del frame principal para cargar una nueva pantalla"""
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

    def mostrar_bienvenida(self):
        self.limpiar_contenido()
        etiqueta = ctk.CTkLabel(self.frame_contenido, text=f"Bienvenido, {self.usuario_actual.nombre_completo}", font=ctk.CTkFont(size=28, weight="bold"))
        etiqueta.pack(expand=True)
        sub_etiqueta = ctk.CTkLabel(self.frame_contenido, text="Selecciona un módulo en el menú lateral para comenzar.", font=ctk.CTkFont(size=16), text_color="gray")
        sub_etiqueta.pack(pady=10)

    # --- FUNCIONES DE LOS MÓDULOS (Navegación) ---
    def abrir_ventas(self):
        self.limpiar_contenido()
        PantallaVentas(self.frame_contenido, self.usuario_actual)

    def abrir_inventario(self):
        self.limpiar_contenido()
        PantallaInventario(self.frame_contenido)

    def abrir_clientes(self):
        self.limpiar_contenido()
        ctk.CTkLabel(self.frame_contenido, text="Módulo de Clientes\n(Próximamente)", font=ctk.CTkFont(size=24)).pack(expand=True)

    def abrir_mermas(self):
        self.limpiar_contenido()
        ctk.CTkLabel(self.frame_contenido, text="Registro de Mermas\n(Próximamente)", font=ctk.CTkFont(size=24)).pack(expand=True)

    def abrir_usuarios(self):
        self.limpiar_contenido()
        PantallaUsuarios(self.frame_contenido)

    def abrir_graficas(self):
        self.limpiar_contenido()
        ctk.CTkLabel(self.frame_contenido, text="Dashboard de Ganancias\n(Próximamente)", font=ctk.CTkFont(size=24)).pack(expand=True)

    # --- FUNCIONES DE SALIDA ---
    def cerrar_sesion(self):
        self.ventana.destroy()
        from gui.login import VentanaLogin
        login = VentanaLogin()
        login.ejecutar()

    def salir_programa(self):
        self.ventana.destroy()
        print("Sistema cerrado correctamente.")

    def ejecutar(self):
        self.ventana.mainloop()