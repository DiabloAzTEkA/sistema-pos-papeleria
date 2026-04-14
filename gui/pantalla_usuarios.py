import customtkinter as ctk
from tkinter import ttk, messagebox
import database.crud_usuarios as crud_usuarios

class PantallaUsuarios:
    def __init__(self, frame_padre):
        self.id_seleccionado = None 
        
        self.frame = ctk.CTkFrame(frame_padre, corner_radius=0, fg_color="transparent")
        self.frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(self.frame, text="Gestión de Personal", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=15)

        self.contenedor = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.contenedor.pack(fill="both", expand=True, padx=20, pady=10)
        
        # --- LADO IZQUIERDO: FORMULARIO ---
        self.frame_form = ctk.CTkFrame(self.contenedor, width=300)
        self.frame_form.pack(side="left", fill="y", padx=(0, 20))
        
        ctk.CTkLabel(self.frame_form, text="Datos del Usuario", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        self.entrada_nombre = ctk.CTkEntry(self.frame_form, placeholder_text="Nombre Completo", width=250)
        self.entrada_nombre.pack(pady=10, padx=20)
        self.entrada_username = ctk.CTkEntry(self.frame_form, placeholder_text="Nombre de Usuario (Login)", width=250)
        self.entrada_username.pack(pady=10, padx=20)
        self.entrada_pass = ctk.CTkEntry(self.frame_form, placeholder_text="Contraseña", show="*", width=250)
        self.entrada_pass.pack(pady=10, padx=20)
        self.combo_rol = ctk.CTkComboBox(self.frame_form, values=["Administrador", "Encargado", "Cajero"], width=250)
        self.combo_rol.pack(pady=10, padx=20)
        self.combo_rol.set("Cajero")
        
        self.frame_botones = ctk.CTkFrame(self.frame_form, fg_color="transparent")
        self.frame_botones.pack(pady=20)
        self.boton_guardar = ctk.CTkButton(self.frame_botones, text="Registrar Nuevo", fg_color="#2e7d32", command=self.registrar_usuario)
        self.boton_guardar.pack(pady=5)
        self.boton_actualizar = ctk.CTkButton(self.frame_botones, text="Actualizar Datos", fg_color="#1976D2", state="disabled", command=self.modificar_usuario)
        self.boton_actualizar.pack(pady=5)
        self.boton_eliminar = ctk.CTkButton(self.frame_botones, text="Eliminar Usuario", fg_color="#d32f2f", state="disabled", command=self.borrar_usuario)
        self.boton_eliminar.pack(pady=5)
        self.boton_limpiar = ctk.CTkButton(self.frame_botones, text="Limpiar / Cancelar", fg_color="gray", command=self.limpiar_formulario)
        self.boton_limpiar.pack(pady=5)

        # --- LADO DERECHO: TABLA ESTILIZADA ---
        self.frame_tabla = ctk.CTkFrame(self.contenedor)
        self.frame_tabla.pack(side="right", fill="both", expand=True)

        # Configuración del estilo de la tabla (Treeview) para que combine con Pape POS
        estilo = ttk.Style()
        estilo.theme_use("default")
        
        # Colores que combinan con el modo oscuro de CustomTkinter
        estilo.configure("Treeview", 
                         background="#2b2b2b", 
                         foreground="white", 
                         rowheight=30, 
                         fieldbackground="#2b2b2b", 
                         borderwidth=0)
        
        # Color de selección (Azul estándar de CTK)
        estilo.map('Treeview', background=[('selected', '#1f538d')])
        
        # Estilo de los encabezados
        estilo.configure("Treeview.Heading", 
                         background="#1f538d", 
                         foreground="white", 
                         relief="flat", 
                         font=('Arial', 10, 'bold'))

        columnas = ("ID", "Nombre", "Usuario", "Rol")
        self.tabla = ttk.Treeview(self.frame_tabla, columns=columnas, show="headings")
        
        for col in columnas:
            self.tabla.heading(col, text=col)
            self.tabla.column(col, anchor="center", width=100)
        
        self.tabla.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabla.bind("<ButtonRelease-1>", self.seleccionar_usuario)
        
        self.cargar_datos()

    def cargar_datos(self):
        # 1. Limpieza visual total
        for item in self.tabla.get_children():
            self.tabla.delete(item)
            
        # 2. Obtener datos del backend
        usuarios = crud_usuarios.obtener_usuarios()
        
        # 3. Validar si llegaron datos
        if not usuarios:
            print("Aviso: No se encontraron usuarios activos en la base de datos.")
            return

        # 4. Insertar en la tabla
        for u in usuarios:
            self.tabla.insert("", "end", values=(u.id_usuario, u.nombre_completo, u.username, u.rol))
    def limpiar_formulario(self):
        self.id_seleccionado = None
        self.entrada_pass.configure(state="normal")
        self.entrada_nombre.delete(0, 'end')
        self.entrada_username.delete(0, 'end')
        self.entrada_pass.delete(0, 'end')
        
        # Restaurar placeholders para evitar el error visual
        self.entrada_nombre.configure(placeholder_text="Nombre Completo")
        self.entrada_username.configure(placeholder_text="Nombre de Usuario (Login)")
        self.entrada_pass.configure(placeholder_text="Contraseña")
        
        self.combo_rol.set("Cajero")
        self.boton_guardar.configure(state="normal")
        self.boton_actualizar.configure(state="disabled")
        self.boton_eliminar.configure(state="disabled")
        self.frame.focus()

    def seleccionar_usuario(self, event):
        item = self.tabla.focus()
        if not item: return
        valores = self.tabla.item(item, "values")
        if not valores: return
        
        self.id_seleccionado = int(valores[0])
        self.entrada_nombre.delete(0, 'end')
        self.entrada_nombre.insert(0, valores[1])
        self.entrada_username.delete(0, 'end')
        self.entrada_username.insert(0, valores[2])
        self.combo_rol.set(valores[3])
        
        self.entrada_pass.configure(state="normal")
        self.entrada_pass.delete(0, 'end')
        self.entrada_pass.configure(state="disabled", placeholder_text="Protegida (Solo lectura)")
        
        self.boton_guardar.configure(state="disabled")
        self.boton_actualizar.configure(state="normal")
        self.boton_eliminar.configure(state="normal")

    def registrar_usuario(self):
        nombre, user, pw, rol = self.entrada_nombre.get(), self.entrada_username.get(), self.entrada_pass.get(), self.combo_rol.get()
        if not nombre or not user or not pw: 
            messagebox.showwarning("Atención", "Faltan datos.")
            return
            
        crud_usuarios.crear_usuario(nombre, user, pw, rol)
        messagebox.showinfo("Éxito", "Usuario registrado.")
        self.limpiar_formulario()
        
        # Le damos 200 milisegundos a SQL Server para terminar de guardar
        self.frame.after(200, self.cargar_datos) 

    def modificar_usuario(self):
        if not self.id_seleccionado: return
        nombre, user, rol = self.entrada_nombre.get(), self.entrada_username.get(), self.combo_rol.get()
        
        crud_usuarios.actualizar_usuario(self.id_seleccionado, nombre, user, rol)
        messagebox.showinfo("Éxito", "Usuario actualizado.")
        self.limpiar_formulario()
        
        # Retraso táctico para refrescar
        self.frame.after(200, self.cargar_datos) 

    def borrar_usuario(self):
        if not self.id_seleccionado or self.id_seleccionado == 1: return
        
        if messagebox.askyesno("Confirmar", "¿Eliminar este usuario?"):
            # Ahora la función nos devuelve dos variables: exito (True/False) y el mensaje
            exito, mensaje = crud_usuarios.eliminar_usuario(self.id_seleccionado)
            
            if exito:
                messagebox.showinfo("Éxito", mensaje)
                self.limpiar_formulario()
                self.frame.after(200, self.cargar_datos)
            else:
                # Si exito es False, mostramos el error de SQL Server en una alerta roja
                messagebox.showerror("Bloqueo de Seguridad", mensaje)