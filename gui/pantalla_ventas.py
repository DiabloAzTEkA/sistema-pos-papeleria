import customtkinter as ctk
from tkinter import ttk, messagebox
import os
from datetime import datetime
from fpdf import FPDF

import database.crud_inventario as inventario
import database.crud_operaciones as operaciones

class PantallaVentas:
    def __init__(self, frame_padre, usuario_actual):
        self.usuario_actual = usuario_actual
        self.carrito = [] 
        self.total_venta = 0.0
        
        self.frame = ctk.CTkFrame(frame_padre, corner_radius=0, fg_color="transparent")
        self.frame.pack(fill="both", expand=True)
        
        # Titulo - Agregamos anchor="n" para pegarlo arriba
        self.etiqueta_titulo = ctk.CTkLabel(self.frame, text="Punto de Venta", font=ctk.CTkFont(size=20, weight="bold"))
        self.etiqueta_titulo.pack(pady=(10, 5), anchor="n") 

        # --- PANEL SUPERIOR: ENTRADA DE DATOS ---
        # Agregamos anchor="n" al pack para pegar el panel completo arriba
        self.frame_entrada = ctk.CTkFrame(self.frame)
        self.frame_entrada.pack(fill="x", padx=20, pady=5, anchor="n") 
        
        # --- NUEVA LÓGICA DEL COMBOBOX DE CLIENTES ---
        # Asegúrate de tener esta lógica correcta. El error del botón viene de aquí.
        try:
            clientes_db = operaciones.obtener_clientes()
            # Creamos el diccionario. OPCIÓN POR DEFECTO IMPORTANTE.
            self.diccionario_clientes = {"Cliente Único (Público General)": 1} 
            
            if clientes_db:
                for c in clientes_db:
                    # Rellenamos el diccionario: Nombre visual -> ID real
                    self.diccionario_clientes[c.razon_social] = c.id_cliente
        except:
            print("Error cargando clientes. Usando valor por defecto.")
            self.diccionario_clientes = {"Cliente Único (Público General)": 1} 
                
        # Extraemos solo los nombres para la lista visual
        lista_nombres = list(self.diccionario_clientes.keys())
        
        # Reducimos pady a 5 para compactar
        ctk.CTkLabel(self.frame_entrada, text="Cliente:").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.combo_cliente = ctk.CTkComboBox(self.frame_entrada, width=280, values=lista_nombres)
        self.combo_cliente.grid(row=0, column=1, padx=10, pady=5)
        self.combo_cliente.set("Cliente Único (Público General)") # Se queda marcada por defecto
        
        # -- Fila del producto --
        # Reducimos pady a 5 para compactar
        ctk.CTkLabel(self.frame_entrada, text="Código de Barras:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        self.entrada_codigo = ctk.CTkEntry(self.frame_entrada, width=200)
        self.entrada_codigo.grid(row=1, column=1, padx=10, pady=5)
        self.entrada_codigo.bind("<Return>", self.agregar_al_carrito) # El lector dispara el Enter
        
        ctk.CTkLabel(self.frame_entrada, text="Cantidad:").grid(row=1, column=2, padx=10, pady=5, sticky="w")
        self.entrada_cantidad = ctk.CTkEntry(self.frame_entrada, width=80)
        self.entrada_cantidad.grid(row=1, column=3, padx=10, pady=5)
        self.entrada_cantidad.insert(0, "1")
        
        # Ponemos el foco en la caja de texto
        self.entrada_codigo.focus()
        


        # --- PANEL CENTRAL: TICKET (TREEVIEW) ---
        estilo = ttk.Style()
        estilo.theme_use("default")
        estilo.configure("Treeview", background="#2b2b2b", foreground="white", rowheight=30, fieldbackground="#2b2b2b", borderwidth=0)
        estilo.map('Treeview', background=[('selected', '#1f538d')])
        estilo.configure("Treeview.Heading", background="#1f538d", foreground="white", relief="flat", font=('Arial', 10, 'bold'))

        columnas = ("ID", "Descripcion", "Cantidad", "Precio U.", "Subtotal")
        self.tabla = ttk.Treeview(self.frame, columns=columnas, show="headings", height=8)
        
        self.tabla.heading("ID", text="Codigo")
        self.tabla.column("ID", width=60, anchor="center")
        self.tabla.heading("Descripcion", text="Descripción del Artículo")
        self.tabla.column("Descripcion", width=300)
        self.tabla.heading("Cantidad", text="Cant.")
        self.tabla.column("Cantidad", width=80, anchor="center")
        self.tabla.heading("Precio U.", text="Precio U.")
        self.tabla.column("Precio U.", width=100, anchor="center")
        self.tabla.heading("Subtotal", text="Subtotal")
        self.tabla.column("Subtotal", width=100, anchor="center")
        
        self.tabla.pack(fill="both", expand=True, padx=20, pady=10)

        # --- PANEL INFERIOR: COBRO ---
        self.frame_cobro = ctk.CTkFrame(self.frame)
        self.frame_cobro.pack(fill="x", padx=20, pady=10)
        
        self.etiqueta_total = ctk.CTkLabel(self.frame_cobro, text="Total: $0.00", font=ctk.CTkFont(size=28, weight="bold"), text_color="#4caf50")
        self.etiqueta_total.pack(side="left", padx=20, pady=15)
        
        # Este boton ahora abre la ventana flotante en lugar de cobrar directamente
        self.boton_abrir_cobro = ctk.CTkButton(self.frame_cobro, text="Cobrar (F12)", font=ctk.CTkFont(size=18, weight="bold"), height=50, command=self.abrir_ventana_cobro)
        self.boton_abrir_cobro.pack(side="right", padx=20, pady=15)
        
        # Puedes presionar F12 en tu teclado para abrir la ventana de cobro rapido
        self.frame.bind_all("<F12>", lambda e: self.abrir_ventana_cobro())

    # --- LÓGICA DE AGREGAR PRODUCTOS ---
    def agregar_al_carrito(self, event=None):
        codigo = self.entrada_codigo.get().strip()
        if not codigo:
            return

        try:
            cantidad = float(self.entrada_cantidad.get())
            
            # Ahora busca estrictamente por el codigo de barras
            producto = inventario.obtener_producto_por_codigo(codigo)
            
            if not producto:
                messagebox.showerror("No encontrado", f"El código '{codigo}' no existe.")
                self.entrada_codigo.delete(0, 'end')
                self.entrada_codigo.focus()
                return
                
            id_prod = producto.id_producto
            stock_disponible = float(producto.stock_actual)
            
            cantidad_en_carrito = sum(item['cantidad'] for item in self.carrito if item['id_producto'] == id_prod)
            if (cantidad + cantidad_en_carrito) > stock_disponible:
                messagebox.showwarning("Stock Insuficiente", f"Stock superado. Disponibles: {stock_disponible}.")
                self.entrada_codigo.delete(0, 'end')
                return
                
            precio = float(producto.precio_venta)
            subtotal = cantidad * precio
            
            self.carrito.append({
                'id_producto': id_prod,
                'descripcion': producto.descripcion,
                'cantidad': cantidad,
                'precio_unitario': precio,
                'subtotal': subtotal
            })
            
            self.tabla.insert("", "end", values=(id_prod, producto.descripcion, cantidad, f"${precio:.2f}", f"${subtotal:.2f}"))
            self.total_venta += subtotal
            self.etiqueta_total.configure(text=f"Total: ${self.total_venta:.2f}")
            
            self.entrada_codigo.delete(0, 'end')
            self.entrada_cantidad.delete(0, 'end')
            self.entrada_cantidad.insert(0, "1")
            self.entrada_codigo.focus()
            
        except ValueError:
            messagebox.showerror("Error", "Revisa la cantidad ingresada.")

    # --- LÓGICA DE LA VENTANA FLOTANTE DE COBRO ---
    def abrir_ventana_cobro(self):
        if not self.carrito:
            messagebox.showwarning("Aviso", "El ticket está vacío.")
            return

        # 1. Crear ventana flotante (TopLevel)
        self.modal = ctk.CTkToplevel(self.frame)
        self.modal.title("Confirmar Pago")
        self.modal.geometry("400x450")
        self.modal.attributes("-topmost", True) # Mantener siempre arriba
        
        # 2. DIBUJAR LOS ELEMENTOS PRIMERO
        ctk.CTkLabel(self.modal, text="Resumen de Cobro", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=20)
        
        ctk.CTkLabel(self.modal, text="TOTAL A PAGAR:", font=ctk.CTkFont(size=16)).pack()
        ctk.CTkLabel(self.modal, text=f"${self.total_venta:.2f}", font=ctk.CTkFont(size=35, weight="bold"), text_color="#4caf50").pack(pady=5)
        
        ctk.CTkLabel(self.modal, text="Efectivo Recibido:", font=ctk.CTkFont(size=16)).pack(pady=(20, 5))
        
        self.entrada_pago_modal = ctk.CTkEntry(self.modal, font=ctk.CTkFont(size=24), justify="center", height=40, width=200)
        self.entrada_pago_modal.pack()
        
        self.etiqueta_cambio = ctk.CTkLabel(self.modal, text="Cambio: $0.00", font=ctk.CTkFont(size=24, weight="bold"), text_color="#2196F3")
        self.etiqueta_cambio.pack(pady=25)

        self.boton_confirmar = ctk.CTkButton(self.modal, text="Confirmar Venta e Imprimir", font=ctk.CTkFont(size=16, weight="bold"), height=45, command=self.procesar_venta_final)
        self.boton_confirmar.pack(pady=10)

        # 3. ASIGNAR LOS EVENTOS (El cálculo automático)
        self.entrada_pago_modal.bind("<KeyRelease>", self.calcular_cambio_real)
        self.entrada_pago_modal.bind("<Return>", lambda e: self.procesar_venta_final())

        # 4. APLICAR EL BLOQUEO Y EL ENFOQUE AL FINAL (La solución al error)
        self.entrada_pago_modal.focus()
        self.modal.grab_set()

    def calcular_cambio_real(self, event=None):
        try:
            texto = self.entrada_pago_modal.get()
            if not texto:
                self.etiqueta_cambio.configure(text="Cambio: $0.00", text_color="#2196F3")
                return
                
            monto_recibido = float(texto)
            cambio = monto_recibido - self.total_venta
            
            if cambio >= 0:
                self.etiqueta_cambio.configure(text=f"Cambio: ${cambio:.2f}", text_color="#4caf50")
            else:
                self.etiqueta_cambio.configure(text="Falta dinero", text_color="#f44336")
        except ValueError:
            self.etiqueta_cambio.configure(text="Inválido", text_color="#f44336")

    def procesar_venta_final(self):
        try:
            monto_recibido = float(self.entrada_pago_modal.get())
            cambio = monto_recibido - self.total_venta
            
            if cambio < 0:
                messagebox.showerror("Error", "Falta dinero para completar la venta.", parent=self.modal)
                return
                
            # -- AQUÍ ESTÁ EL ARREGLO PARA QUE EL BOTÓN FUNCIONE --
            # 1. Leemos el NOMBRE que está seleccionado visualmente en la ventana principal
            nombre_seleccionado = self.combo_cliente.get()
            
            # 2. Traducimos ese nombre a un ID real usando nuestro diccionario interno
            # Si no lo encuentra, usa el ID 1 (público general) por seguridad
            id_cliente = self.diccionario_clientes.get(nombre_seleccionado, 1) 
            
            # 3. Registrar en SQL (Como ya tienes Triggers y Vistas, esto será muy rápido)
            id_venta = operaciones.registrar_venta(
                id_usuario=self.usuario_actual.id_usuario,
                id_cliente=id_cliente,
                total=self.total_venta,
                monto_recibido=monto_recibido,
                cambio_devuelto=cambio,
                lista_productos=self.carrito
            )
            
            if id_venta:
                # 1. Obtenemos el nombre que está en el ComboBox
                nombre_cliente_ticket = self.combo_cliente.get()
                
                # 2. Se lo enviamos a la función del ticket (agregamos el cuarto parámetro)
                ruta_pdf = self.generar_ticket_termico(id_venta, monto_recibido, cambio, nombre_cliente_ticket)
                
                messagebox.showinfo("Éxito", f"Venta #{id_venta} registrada con éxito.", parent=self.modal)
                
                # 4. LIMPIEZA FINAL: CERRAR VENTANA Y BORRAR TICKET
                # Primero destruimos el modal
                self.modal.destroy()
                
                # Luego limpiamos la pantalla de atrás
                self.carrito.clear()
                self.total_venta = 0.0
                self.etiqueta_total.configure(text="Total: $0.00")
                for item in self.tabla.get_children():
                    self.tabla.delete(item)
                
                # Devolvemos el foco a la caja de texto para el lector
                self.entrada_codigo.focus()
            else:
                messagebox.showerror("Error", "Problema crítico al guardar en base de datos. Venta cancelada.", parent=self.modal)
                # No cerramos el modal para que el cajero pueda intentarlo de nuevo o revisar
                
        except ValueError:
            messagebox.showerror("Error", "Por favor ingresa un monto válido (números).", parent=self.modal)
        except Exception as e:
            # Captura cualquier otro error y muéstralo en terminal (revisa tu terminal si esto sale)
            print(f"Error inesperado al cobrar: {e}")
            messagebox.showerror("Error", f"Error inesperado: {e}", parent=self.modal)
    
    def generar_ticket_termico(self, id_venta, monto_recibido, cambio, nombre_cliente):
        if not os.path.exists("tickets"):
            os.makedirs("tickets")
            
        # Ruta de la imagen del logo (ajusta la extensión .png o .jpg si es necesario)
        ruta_logo = "assets/logopape.png"
        
        # --- NUEVA LÓGICA DE ALTURA DINÁMICA ---
        # Aumentamos la altura dinámica base aún más (de 140 a 160mm) 
        # para dar espacio al logo más grande y evitar amontonamiento.
        altura_dinamica = 140 + (len(self.carrito) * 8)
        
        # Usamos FPDF con un tamaño personalizado de 80mm de ancho (ancho típico de ticket térmico)
        pdf = FPDF(orientation='P', unit='mm', format=(80, altura_dinamica))
        pdf.add_page()
        pdf.set_margins(5, 5, 5) # Márgenes muy pequeños para aprovechar el papel
        pdf.set_auto_page_break(auto=True, margin=5)
        
        # --- DIBUJAR LOGOTIPO CENTRADO Y MÁS GRANDE (CORRECCIÓN) ---
        # Definimos la posición Y inicial
        pdf.set_y(5)
        
        # Verificamos si la imagen del logo existe
        if os.path.exists(ruta_logo):
            # CALCULOS PARA CENTRADO Y TAMAÑO
            # Ancho de página: 80mm
            # Queremos un logo mucho más grande para mejorar la visibilidad.
            logo_width = 60 # Antes era 30. Aumentamos al doble.
            
            # Cálculo de centrado (x):
            # x = (PageWidth - LogoWidth) / 2 = (80 - 60) / 2 = 10mm
            pos_x = 10 
            pos_y = 5 # Mantenemos la posición vertical inicial
            
            # Insertar la imagen con las nuevas medidas y posición
            # fpdf2 mantiene el aspecto ratio si solo se da un 'w'
            pdf.image(ruta_logo, x=pos_x, y=pos_y, w=logo_width)
            
            # AUMENTAR EL BRINCO DE LÍNEA PARA EVITAR SOLAPAMIENTO
            # El logo es mucho más grande, así que necesitamos más espacio debajo.
            # Antes: pdf.ln(22). Ahora calculamos un espacio seguro.
            pdf.ln(25) 
        else:
            # Plan de respaldo si no hay logo
            pdf.set_font("Courier", 'B', 14)
            pdf.cell(70, 6, txt="PAPELERÍA PAPE", ln=True, align='C')
            pdf.ln(2)
        
        # --- EL RESTO DEL TICKET QUEDA IGUAL ---
        # Información de la papelería
        pdf.set_font("Courier", size=8)
        pdf.cell(70, 4, txt="RFC: PAPE123456789", ln=True, align='C')
        pdf.cell(70, 4, txt="Dir: Arandas, Jalisco", ln=True, align='C')
        pdf.ln(2)
        
        # Información de la venta
        pdf.cell(70, 4, txt=f"Ticket No: {id_venta}", ln=True, align='C')
        pdf.cell(70, 4, txt=f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", ln=True, align='C')
        
        # Nombre del cliente
        pdf.set_font("Courier", 'B', 8)
        pdf.cell(70, 4, txt=f"CLIENTE: {nombre_cliente[:30]}", ln=True, align='C')
        
        # Atendió
        pdf.set_font("Courier", size=8)
        pdf.cell(70, 4, txt=f"Atendió: {self.usuario_actual.nombre_completo[:15]}", ln=True, align='C')
        pdf.ln(2)
        
        # Línea divisoria
        pdf.cell(70, 3, txt="-"*35, ln=True, align='C')
        
        # Detalles de productos (Tabla compacta)
        pdf.set_font("Courier", 'B', 8)
        pdf.cell(35, 4, txt="Artículo", border=0)
        pdf.cell(10, 4, txt="Cant", border=0, align='C')
        pdf.cell(25, 4, txt="Importe", border=0, align='R')
        pdf.ln(4)
        
        pdf.set_font("Courier", size=8)
        for item in self.carrito:
            # Cortamos descripciones muy largas
            desc = item['descripcion'][:15]
            pdf.cell(35, 4, txt=desc, border=0)
            pdf.cell(10, 4, txt=str(int(item['cantidad'])), border=0, align='C')
            pdf.cell(25, 4, txt=f"${item['subtotal']:.2f}", border=0, align='R')
            pdf.ln(4)
            
        # Línea divisoria
        pdf.cell(70, 3, txt="-"*35, ln=True, align='C')
        
        # Totales destacados
        pdf.set_font("Courier", 'B', 10)
        pdf.cell(40, 5, txt="TOTAL:", border=0, align='R')
        pdf.cell(30, 5, txt=f"${self.total_venta:.2f}", border=0, align='R')
        pdf.ln(6)
        
        pdf.set_font("Courier", size=8)
        pdf.cell(40, 4, txt="Efectivo:", border=0, align='R')
        pdf.cell(30, 4, txt=f"${monto_recibido:.2f}", border=0, align='R')
        pdf.ln(4)
        
        pdf.cell(40, 4, txt="Cambio:", border=0, align='R')
        pdf.cell(30, 4, txt=f"${cambio:.2f}", border=0, align='R')
        pdf.ln(8)
        
        # Pie de ticket
        pdf.set_font("Courier", 'I', 8)
        pdf.cell(70, 4, txt="¡Gracias por su compra!", ln=True, align='C')
        
        # Guardar el archivo con un nombre único
        nombre_archivo = f"tickets/Ticket_{id_venta}_{datetime.now().strftime('%H%M%S')}.pdf"
        pdf.output(nombre_archivo)
        return nombre_archivo