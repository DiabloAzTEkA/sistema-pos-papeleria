import customtkinter as ctk
import database.crud_usuarios as usuarios
from gui.menu_principal import MenuPrincipal

class VentanaLogin:
    def __init__(self):
        # Configuracion basica de la ventana
        self.ventana = ctk.CTk()
        self.ventana.title("Sistema POS - Inicio de Sesion")
        self.ventana.geometry("400x350")
        self.ventana.eval('tk::PlaceWindow . center') # Centrar en la pantalla
        
        # Titulo
        self.etiqueta_titulo = ctk.CTkLabel(self.ventana, text="Bienvenido al Sistema", font=("Arial", 20, "bold"))
        self.etiqueta_titulo.pack(pady=30)
        
        # Campo de Usuario
        self.entrada_usuario = ctk.CTkEntry(self.ventana, placeholder_text="Usuario", width=250)
        self.entrada_usuario.pack(pady=10)
        
        # Campo de Contraseña (con el parametro show para ocultar el texto)
        self.entrada_password = ctk.CTkEntry(self.ventana, placeholder_text="Contraseña", width=250, show="*")
        self.entrada_password.pack(pady=10)
        
        # Etiqueta para mostrar mensajes de error
        self.etiqueta_mensaje = ctk.CTkLabel(self.ventana, text="", text_color="red")
        self.etiqueta_mensaje.pack(pady=5)
        
        # Boton de Iniciar Sesion
        self.boton_login = ctk.CTkButton(self.ventana, text="Iniciar Sesion", command=self.verificar_credenciales)
        self.boton_login.pack(pady=20)
        
    def verificar_credenciales(self):
        user = self.entrada_usuario.get()
        password = self.entrada_password.get()
        
        # Consultamos directamente a la base de datos si las credenciales son correctas
        usuario_valido = usuarios.verificar_login(user, password)
        
        if usuario_valido:
            print(f"Sesion iniciada por: {usuario_valido.nombre_completo}")

            # 1. Destruimos (cerramos) la ventana de login actual
            self.ventana.destroy()

            # 2. Instanciamos y abrimos el menu principal pasandole los datos del usuario
            menu = MenuPrincipal(usuario_valido)
            menu.ejecutar()
        else:
            self.etiqueta_mensaje.configure(text="Usuario o contraseña incorrectos", text_color="red")
                
    def ejecutar(self):
        self.ventana.mainloop()
