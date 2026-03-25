from gui.login import VentanaLogin

def iniciar_sistema():
    # Instanciamos y ejecutamos la ventana de login
    app = VentanaLogin()
    app.ejecutar()

if __name__ == "__main__":
    iniciar_sistema()