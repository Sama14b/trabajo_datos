DROP DATABASE IF EXISTS db_eventos;
CREATE DATABASE db_eventos;
USE db_eventos;

# Tablas de Dimensiones

CREATE TABLE DIM_TIEMPO (
    id_tiempo INT AUTO_INCREMENT PRIMARY KEY,
    año INT NOT NULL,
    trimestre INT NOT NULL,
    mes INT NOT NULL,
    nombre_mes VARCHAR(50) NOT NULL,
    temporada VARCHAR(50) NOT NULL
);

CREATE TABLE DIM_CIUDAD (
    id_ciudad INT AUTO_INCREMENT PRIMARY KEY,
    codigo_ine VARCHAR(10) NOT NULL,
    nombre_ciudad VARCHAR(100) NOT NULL,
    provincia VARCHAR(50) NOT NULL,
    comunidad_autonoma VARCHAR(50) NOT NULL,
    latitud DECIMAL(10, 6),
    longitud DECIMAL(10, 6),
    poblacion INT,
    superficie_km2 DECIMAL(10, 2),
    wikidata_id VARCHAR(50)
);

CREATE TABLE DIM_EVENTO (
    id_evento INT AUTO_INCREMENT PRIMARY KEY,
    nombre_evento VARCHAR(150) NOT NULL,
    edicion_año INT,
    fecha_inicio DATE,
    fecha_fin DATE,
    duracion_dias INT,
    celebrado BOOLEAN,
    wikidata_id VARCHAR(50)
);

CREATE TABLE DIM_INCIDENCIA (
    id_incidencia INT AUTO_INCREMENT PRIMARY KEY,
    tipo_incidencia VARCHAR(100) NOT NULL,
    descripcion VARCHAR(255),
    ambito_ciudad VARCHAR(100),
    afecta_a VARCHAR(100),
    fecha_inicio DATE,
    fecha_fin DATE
);

CREATE TABLE DIM_PROCEDENCIA (
    id_procedencia INT AUTO_INCREMENT PRIMARY KEY,
    procedencia VARCHAR(100) NOT NULL
);

CREATE TABLE DIM_TIPO_ALOJAMIENTO (
    id_tipo_alojamiento INT AUTO_INCREMENT PRIMARY KEY,
    tipo VARCHAR(100) NOT NULL
);

CREATE TABLE DIM_MEDIO_TRANSPORTE (
    id_medio INT AUTO_INCREMENT PRIMARY KEY,
    medio VARCHAR(100) NOT NULL,
    ambito VARCHAR(100),
    operador VARCHAR(100)
);

# Tablas de Hechos

CREATE TABLE HECHO_DEMANDA_HOTELERA (
    id_tiempo INT NOT NULL,
    id_ciudad INT NOT NULL,
    id_evento INT,
    id_incidencia INT,
    id_procedencia INT NOT NULL,
    viajeros INT,
    pernoctaciones INT,
    estancia_media DECIMAL(5, 2),
    FOREIGN KEY (id_tiempo) REFERENCES DIM_TIEMPO(id_tiempo),
    FOREIGN KEY (id_ciudad) REFERENCES DIM_CIUDAD(id_ciudad),
    FOREIGN KEY (id_evento) REFERENCES DIM_EVENTO(id_evento),
    FOREIGN KEY (id_incidencia) REFERENCES DIM_INCIDENCIA(id_incidencia),
    FOREIGN KEY (id_procedencia) REFERENCES DIM_PROCEDENCIA(id_procedencia)
);

CREATE TABLE HECHO_OFERTA_ALOJAMIENTO (
    id_tiempo INT NOT NULL,
    id_ciudad INT NOT NULL,
    id_evento INT,
    id_incidencia INT,
    id_tipo_alojamiento INT NOT NULL,
    establecimientos INT,
    plazas INT,
    grado_ocupacion DECIMAL(5, 2),
    altas_registro INT,
    FOREIGN KEY (id_tiempo) REFERENCES DIM_TIEMPO(id_tiempo),
    FOREIGN KEY (id_ciudad) REFERENCES DIM_CIUDAD(id_ciudad),
    FOREIGN KEY (id_evento) REFERENCES DIM_EVENTO(id_evento),
    FOREIGN KEY (id_incidencia) REFERENCES DIM_INCIDENCIA(id_incidencia),
    FOREIGN KEY (id_tipo_alojamiento) REFERENCES DIM_TIPO_ALOJAMIENTO(id_tipo_alojamiento)
);

CREATE TABLE HECHO_MOVILIDAD (
    id_tiempo INT NOT NULL,
    id_ciudad INT NOT NULL,
    id_evento INT,
    id_incidencia INT,
    id_medio INT NOT NULL,
    viajeros INT,
    FOREIGN KEY (id_tiempo) REFERENCES DIM_TIEMPO(id_tiempo),
    FOREIGN KEY (id_ciudad) REFERENCES DIM_CIUDAD(id_ciudad),
    FOREIGN KEY (id_evento) REFERENCES DIM_EVENTO(id_evento),
    FOREIGN KEY (id_incidencia) REFERENCES DIM_INCIDENCIA(id_incidencia),
    FOREIGN KEY (id_medio) REFERENCES DIM_MEDIO_TRANSPORTE(id_medio)
);

# Índices

CREATE INDEX idx_tiempo_año_mes ON DIM_TIEMPO(año, mes); # para buscar por periodo de tiempo
CREATE INDEX idx_ciudad_provincia ON DIM_CIUDAD(provincia); # para buscar por provincia
CREATE INDEX idx_evento_año ON DIM_EVENTO(edicion_año); # para buscar por ediciones
CREATE INDEX idx_evento_nombre ON DIM_EVENTO(nombre_evento); # para buscar por evento