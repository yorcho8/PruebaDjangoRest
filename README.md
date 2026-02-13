JORGE CRISTIAN PEREZ RODRIGUEZ

1-. Preparacion
- Python 3.10 o superior
- pip
- Entorno virtual

2-. Crear y Activar el entorno virtual
-python -m venv venv
-venv/Scripts/Activate

3.- Instalar dependencias
-pip install django djangorestframework

4-. Migraciones
-python manage-py makemigrations
-python manage.py migrate

5.-Base de datos de prueba SEED

python manage.py seed

6.- Ejecutar Servidor
python manage.py runserver (opcional el puerto)

7.- Pruebas
python manage.py test core -v 2

DESICIONES TECNICAS
1. Calculo en tiempo real: no se almacena el total de la venta (subtotal+tax) en la BD, se calcula para evitar renundancia
2. Cierre: el cierre de remison se hace en transaction.atomic()
3. Consultas: se utiliza select_related y prefetch_related en los view para evitar problemas en los endpoint
4. Paginacion: se usa tamaño de la pagina de 20
5. Validaciones: se utilizaron las necesarias
6. Zona horaria: se utilizo el timezone de Mexico city para el cierre de reportes
7. Interfaz: se incluyo una sencilla interfaz al iniciar el servidor en caso de hacer insert manuales ademas de mas informacion de las restricciones y errores
