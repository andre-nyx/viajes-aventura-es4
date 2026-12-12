# Viajes Aventura - Sistema de Gestión Turística 

## Estructura del Proyecto
- `database/`: Conexión y scripts de base de datos.
- `models/`: Clases del dominio (`Destino`, `PaqueteTuristico`, `Usuario`, `Reserva`).
- `utils/`: Herramientas de validación, hashing y seguridad.
- `main.py`: Punto de entrada y menú principal del sistema.

## Equipo de Trabajo

- **Integrante 1:** [Javiera Tabilo]
## Prompts de IA Utilizados
1. Para analizar la evaluación y saber por dónde empezar

"Analiza la guía y la rúbrica completa de la Evaluación Sumativa 4 del proyecto Viajes Aventura. Explícame de manera sencilla de qué trata el proyecto, cuál es su objetivo, qué problemas de la empresa debemos solucionar y cuáles son los requisitos más importantes que debemos cumplir.
Como soy la Integrante 1, Líder de Proyecto y Analista Funcional, necesito identificar específicamente cuáles son mis responsabilidades, qué archivos debo programar y qué conocimientos de Programación Orientada a Objetos y bases de datos necesito aplicar.
También ayúdame a identificar los criterios de evaluación más importantes y a organizar las tareas que debo realizar para comenzar a avanzar sin modificar el trabajo de mis compañeros."

2. Para desarrollar la clase Destino y sus operaciones CRUD

"Ayúdame a desarrollar la clase Destino en el archivo models/destino.py, siguiendo los requisitos de la Evaluación Sumativa 4 y el Diagrama de Clases UML que ya tenemos realizado.
Necesito implementar sus atributos privados, aplicar encapsulamiento y desarrollar las cuatro operaciones CRUD: crear, listar, modificar y eliminar destinos turísticos.
Explícame cómo se realiza cada método, para qué sirve y cómo conectarlo con la base de datos MySQL utilizando el archivo database/conexion.py que ya desarrolló mi compañero.
Quiero que me entregues el código con comentarios sencillos para entenderlo y poder explicar cómo funciona durante mi defensa individual."

3. Para desarrollar la clase PaqueteTuristico y su lógica comercial

"Ayúdame a desarrollar la clase PaqueteTuristico en el archivo models/paquete.py, siguiendo lo solicitado en la Evaluación Sumativa 4 y respetando nuestro Diagrama de Clases UML.
Necesito que la clase permita crear paquetes turísticos, asociar varios destinos a un mismo paquete, manejar fechas de inicio y término, y controlar los cupos disponibles.
También necesito implementar los métodos para agregar destinos, verificar la disponibilidad de cupos y calcular automáticamente el costo total sumando los precios de los destinos seleccionados.
Explícame paso a paso cómo desarrollar esta lógica comercial, cómo relacionarla con las tablas existentes en MySQL y cómo hacer que funcione correctamente con la clase Destino, sin modificar el código de mis compañeros."

4. Para probar las clases y comprobar su funcionamiento con MySQL

"Ayúdame a probar las clases Destino y PaqueteTuristico que desarrollé para el proyecto Viajes Aventura, utilizando Visual Studio Code, Python, MySQL y XAMPP.
Necesito comprobar que las operaciones CRUD de Destino funcionen correctamente y que los datos se guarden, consulten, modifiquen y eliminen desde la base de datos.
También quiero probar que PaqueteTuristico permita agregar varios destinos, verificar los cupos disponibles y calcular correctamente el costo total.
Guíame paso a paso con los comandos que debo ejecutar en la terminal, los resultados que deberían aparecer y cómo comprobar los registros desde phpMyAdmin.
Si aparece algún error, ayúdame a identificarlo y corregirlo antes de continuar con la siguiente prueba."

5. Para revisar mi trabajo y subir los cambios a GitHub

"Revisa el código que desarrollé en los archivos models/destino.py y models/paquete.py para comprobar que cumple con los requisitos de la Evaluación Sumativa 4, la rúbrica y el Diagrama de Clases UML.
Necesito verificar que los atributos, métodos CRUD, asociaciones entre destinos y paquetes, disponibilidad de cupos y cálculo del costo total estén correctamente implementados.
También quiero comprobar que mis archivos funcionen con la conexión MySQL existente y que no afecten el trabajo de mis compañeros.
Después de revisar y probar el código, explícame los comandos de Git que debo utilizar desde la terminal de Visual Studio Code para subir únicamente mis cambios al repositorio de GitHub.
Indícame cómo utilizar git status, git add, git commit y git push, qué archivos no debo subir, y ayúdame a escribir un título y una descripción para el commit."

- **Integrante 2:** [Benjamin Barraza]
## Prompts de IA Utilizados
1. Para entender la evaluación y repartir el trabajo
"Analiza esta guía de la Evaluación Sumativa 4 y la rúbrica completa. Como no pude asistir a varias clases, explícame de qué trata el proyecto, qué hay que entregar, cuánto vale cada criterio y cómo podemos dividir el trabajo en un grupo de 3 integrantes."
2. Para revisar el avance de mi compañera y validar mi código base de conexión
"Revisa el informe que ya viene con la parte hecha de la Integrante 1 (Secciones 1 a 3) para ver si coincide todo con lo que pide la guía y la rúbrica. Además, revisa este código de conexión a MySQL (conexion.py) que tengo armado para ver si me sirve o si tengo que empezar desde cero."
3. Para ajustar mi base de datos y mis clases POO al Diagrama UML
"Aplícame los ajustes que me recomendaste para que mi código coincida al 100% con el Diagrama de Clases UML de mi compañera: cambiar nivel_acceso a VARCHAR(50), eliminar rut y adaptar los modelos Usuario, Cliente, Administrador y Reserva usando los métodos ejecutar, consultar y transaccion de mi ConexionDB."
4. Para probar mi código en VS Code y subirlo limpio a GitHub Desktop
"Pásame los códigos ya con todos los cambios implementados y dime cómo puedo probar en Visual Studio Code que todo está funcionando como debería con MySQL en XAMPP. También dime qué archivos locales no debo subir al repositorio y dame un título y descripción para el commit en GitHub Desktop."
5. Para redactar las Secciones 4 y 5 del informe y revisar mi diagrama relacional
"Ayúdame a redactar la Sección 4 (Planificación Ágil) y la Sección 5 (Implementación POO y Persistencia) basándote en el mismo estilo de mi compañera, poniendo una explicación debajo de cada tabla o diagrama, pero usando únicamente lo que exige la guía sin inventar puntos extra. También revisa esta captura del diagrama relacional que generé en phpMyAdmin para confirmar si está bien."

- **Integrante 3:** [Catalina Honores]
## Prompts de IA Utilizados
1. "Necesito desarrollar paso a paso mi parte de la Evaluación Sumativa 4 (caso Viajes Aventura) asumiendo el rol de Especialista en Seguridad y QA: cifrado de contraseñas con bcrypt, validaciones de entrada, control de acceso en main.py, pruebas de robustez y redacción de las secciones de seguridad, análisis de IA y conclusiones. Hagamos mi parte paso a paso como si viéramos la misma pantalla por favor, pero solo entender como puedo hacerlo".
2. "Estos archivos están dentro de utils y fuera de las carpetas; revisa cómo están estructurados para integrar mis módulos completos."
3. "¿Cómo separamos lo de administrador con usuario? Porque debería salir un apartado de menú administrador y usuario, y que el administrador pueda ver los usuarios ingresados, por ejemplo entregarle un rol a algún trabajador para que pueda ingresar para ver las reservas y tal dime como se podría hacer".
4. "¿Y por ejemplo borrar un usuario? Pero que bloquee cuando quiero borrar al administrador, pero no suceda el bloqueo cuando voy a borrar a un trabajador que tiene el rol administrador."