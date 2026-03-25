import pyodbc

def conectar():
    try:
        server = r'BLAZKO\SQLEXPRESS'
        database = 'Pape'
        
        conexion = pyodbc.connect(
            'DRIVER={ODBC Driver 17 for SQL Server};'
            f'SERVER={server};'
            f'DATABASE={database};'
            'Trusted_Connection=yes;'
        )
        return conexion
    
    except Exception as e:
        print(f"Error al conectar a la base de datos:\n{e}")
        return None
    