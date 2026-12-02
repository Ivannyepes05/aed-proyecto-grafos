#!/usr/bin/env python3
"""Genera el escenario de demostración FICTICIO de España peninsular (data/espana_demo/).

AVISO: las carreteras NO son reales. Son tramos rectos (con una pequeña curvatura) que unen ciudades y pueblos
reales siguiendo, a grandes rasgos, los corredores de las autovías (A-1, A-2, A-3, A-4, A-5, A-6, AP-7...).
Las coordenadas de las ciudades son aproximadas. Sirve para ver el sistema funcionando sobre todo el territorio
sin descargar nada. Para datos reales usad scripts/descargar_osm.py.

Produce los tres conjuntos de datos independientes:
    grafo.graph, region.json (bases, hospitales, zonas) y flotas/estandar.json (ambulancias).
Es determinista: siempre genera exactamente los mismos ficheros.
"""
import json
import math
import os
import random
from collections import deque

# --------------------------------------------------------------------------- lugares (lat, lon aproximadas)
L = {
    "Madrid": (40.4168, -3.7038), "Barcelona": (41.3874, 2.1686), "Valencia": (39.4699, -0.3763),
    "Sevilla": (37.3891, -5.9845), "Zaragoza": (41.6488, -0.8891), "Málaga": (36.7213, -4.4214),
    "Murcia": (37.9922, -1.1307), "Bilbao": (43.2630, -2.9350), "Valladolid": (41.6523, -4.7245),
    "Vigo": (42.2406, -8.7207), "A Coruña": (43.3623, -8.4115), "Granada": (37.1773, -3.5986),
    "Alicante": (38.3452, -0.4810), "Córdoba": (37.8882, -4.7794), "Badajoz": (38.8794, -6.9707),
    "Salamanca": (40.9701, -5.6635), "Burgos": (42.3439, -3.6969), "Pamplona": (42.8125, -1.6458),
    "San Sebastián": (43.3183, -1.9812), "Santander": (43.4623, -3.8100), "Oviedo": (43.3614, -5.8494),
    "León": (42.5987, -5.5671), "Toledo": (39.8628, -4.0273), "Albacete": (38.9943, -1.8585),
    "Cáceres": (39.4753, -6.3724), "Almería": (36.8340, -2.4637), "Cádiz": (36.5271, -6.2886),
    "Huelva": (37.2614, -6.9447), "Jaén": (37.7796, -3.7849), "Tarragona": (41.1189, 1.2445),
    "Lleida": (41.6176, 0.6200), "Girona": (41.9794, 2.8214), "Castellón": (39.9864, -0.0513),
    "Logroño": (42.4627, -2.4449), "Teruel": (40.3456, -1.1065), "Cuenca": (40.0704, -2.1374),
    "Ciudad Real": (38.9863, -3.9291), "Lugo": (43.0097, -7.5568), "Ourense": (42.3358, -7.8639),
    "Segovia": (40.9429, -4.1088), "Soria": (41.7636, -2.4649), "Huesca": (42.1401, -0.4089),
    "Santiago": (42.8782, -8.5448), "Vitoria": (42.8467, -2.6716), "Palencia": (42.0096, -4.5288),
    "Zamora": (41.5033, -5.7446), "Ávila": (40.6564, -4.6811), "Mérida": (38.9161, -6.3437),
    # pueblos y ciudades intermedias (por donde pasan los corredores)
    "Guadalajara": (40.6329, -3.1669), "Calatayud": (41.3533, -1.6436), "Tortosa": (40.8126, 0.5216),
    "Gandía": (38.9680, -0.1810), "Elche": (38.2699, -0.6981), "Lorca": (37.6712, -1.7017),
    "Huércal-Overa": (37.3896, -1.9420), "Guadix": (37.2998, -3.1395), "Baza": (37.4900, -2.7700),
    "Puerto Lumbreras": (37.5600, -1.8100), "Antequera": (37.0194, -4.5612), "Andújar": (38.0391, -4.0509),
    "Écija": (37.5424, -5.0825), "Jerez": (36.6850, -6.1261), "Lucena": (37.4088, -4.4852),
    "Marbella": (36.5100, -4.8826), "Algeciras": (36.1408, -5.4562), "Vejer": (36.2532, -5.9658),
    "Aranjuez": (40.0333, -3.6027), "Madridejos": (39.4720, -3.5410), "Valdepeñas": (38.7612, -3.3856),
    "Bailén": (38.0956, -3.7787), "Talavera": (39.9635, -4.8308), "Navalmoral": (39.8906, -5.5368),
    "Zafra": (38.4171, -6.4192), "Tarancón": (40.0165, -3.0058), "Requena": (39.4887, -1.1018),
    "Hellín": (38.5111, -1.7014), "Cieza": (38.2398, -1.4182), "Almansa": (38.8697, -1.0975),
    "Villena": (38.6359, -0.8650), "Mota del Cuervo": (39.5008, -2.8685), "Ocaña": (39.9553, -3.4994),
    "Villacastín": (40.7525, -4.4202), "Medina del Campo": (41.3125, -4.9139), "Cuéllar": (41.4010, -4.3140),
    "Plasencia": (40.0307, -6.0883), "Aranda de Duero": (41.6704, -3.6892), "Somosierra": (41.1366, -3.5800),
    "Miranda de Ebro": (42.6859, -2.9473), "Calahorra": (42.3057, -1.9650), "Tudela": (42.0617, -1.6061),
    "Tolosa": (43.1347, -2.0750), "Burgo de Osma": (41.5851, -3.0684), "Ágreda": (41.8540, -1.9250),
    "Sagunto": (39.6830, -0.2790), "Barbastro": (42.0355, 0.1270), "Monzón": (41.9100, 0.2000),
    "Castro Urdiales": (43.3833, -3.2200), "Torrelavega": (43.3489, -4.0476), "Llanes": (43.4200, -4.7500),
    "Gijón": (43.5322, -5.6611), "Aguilar de Campoo": (42.7925, -4.2575), "Sahagún": (42.3711, -5.0328),
    "Benavente": (42.0020, -5.6770), "Astorga": (42.4584, -6.0560), "Ponferrada": (42.5466, -6.5963),
    "Verín": (41.9400, -7.4390), "Figueres": (42.2660, 2.9600), "Tordesillas": (41.5018, -5.0034),
    "Igualada": (41.5790, 1.6170), "Daroca": (41.1130, -1.4140), "Peñafiel": (41.5959, -4.1196),
}

# Ciudades con red urbana propia (anillo + radios); el resto son un único vértice.
GRANDES = {"Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza", "Málaga", "Murcia", "Bilbao", "Valladolid",
           "Vigo", "A Coruña", "Granada", "Alicante", "Córdoba", "Badajoz", "Salamanca", "Burgos", "Pamplona",
           "San Sebastián", "Santander", "Oviedo", "León", "Toledo", "Albacete", "Cáceres", "Almería", "Cádiz",
           "Huelva", "Jaén", "Tarragona", "Lleida", "Girona", "Castellón", "Logroño", "Ciudad Real", "Lugo",
           "Ourense", "Santiago", "Vitoria", "Gijón", "Elche", "Jerez", "Mérida", "Palencia", "Zamora"}

# Corredores: (clase, [lugares en orden]). clase 0 = autovía (100 km/h), 1 = nacional (90), 2 = convencional (80).
CORREDORES = [
    (0, ["Madrid", "Guadalajara", "Calatayud", "Zaragoza", "Lleida", "Igualada", "Barcelona"]),          # A-2
    (0, ["Barcelona", "Girona", "Figueres"]),                                                             # AP-7 norte
    (0, ["Barcelona", "Tarragona", "Tortosa", "Castellón", "Sagunto", "Valencia"]),                       # AP-7 sur
    (0, ["Valencia", "Gandía", "Alicante", "Elche", "Murcia"]),                                           # AP-7 / A-7
    (0, ["Madrid", "Tarancón", "Cuenca", "Requena", "Valencia"]),                                         # A-3
    (0, ["Madrid", "Aranjuez", "Madridejos", "Valdepeñas", "Bailén"]),                                    # A-4
    (0, ["Bailén", "Andújar", "Córdoba", "Écija", "Sevilla"]),                                            # A-4
    (0, ["Sevilla", "Jerez", "Cádiz"]),                                                                   # AP-4
    (0, ["Madrid", "Talavera", "Navalmoral", "Cáceres", "Mérida", "Badajoz"]),                            # A-5
    (0, ["Madrid", "Villacastín", "Medina del Campo", "Valladolid"]),                                     # A-6
    (0, ["Madrid", "Somosierra", "Aranda de Duero", "Burgos"]),                                           # A-1
    (0, ["Burgos", "Miranda de Ebro", "Vitoria", "Bilbao"]),                                              # A-1 / AP-1
    (0, ["Vitoria", "Tolosa", "San Sebastián"]),
    (0, ["Valladolid", "Palencia", "Burgos"]),                                                            # A-62
    (0, ["Valladolid", "Tordesillas", "Zamora", "Benavente", "Astorga", "León"]),
    (0, ["León", "Oviedo", "Gijón"]),                                                                     # A-66 / AP-66
    (0, ["Oviedo", "Llanes", "Torrelavega", "Santander", "Castro Urdiales", "Bilbao"]),                   # A-8
    (0, ["Sevilla", "Huelva"]),
    (0, ["Sevilla", "Zafra", "Mérida"]),                                                                  # A-66
    (0, ["Granada", "Antequera", "Málaga"]),                                                              # A-92
    (0, ["Málaga", "Marbella", "Algeciras", "Vejer", "Cádiz"]),                                           # AP-7 / A-7
    (0, ["Granada", "Jaén"]), (0, ["Jaén", "Bailén"]),
    (0, ["Córdoba", "Lucena", "Antequera"]),
    (0, ["Murcia", "Lorca", "Huércal-Overa", "Almería"]),                                                 # A-7
    (0, ["Almería", "Guadix", "Granada"]),                                                                # A-92
    (1, ["Granada", "Baza", "Puerto Lumbreras", "Lorca"]),
    (0, ["Zaragoza", "Tudela", "Calahorra", "Logroño"]),                                                  # AP-68
    (0, ["Logroño", "Miranda de Ebro"]), (0, ["Tudela", "Pamplona"]), (0, ["Pamplona", "Tolosa"]),
    (1, ["Pamplona", "Vitoria"]),
    (1, ["Zaragoza", "Daroca", "Teruel"]), (1, ["Teruel", "Sagunto"]), (1, ["Teruel", "Cuenca"]),
    (1, ["Zaragoza", "Huesca"]), (1, ["Huesca", "Barbastro", "Monzón", "Lleida"]),
    (1, ["Albacete", "Hellín", "Cieza", "Murcia"]),
    (1, ["Albacete", "Almansa", "Villena", "Alicante"]), (1, ["Almansa", "Gandía"]),
    (1, ["Albacete", "Mota del Cuervo", "Ocaña"]), (1, ["Ocaña", "Aranjuez"]),
    (1, ["Cuenca", "Albacete"]),
    (1, ["Toledo", "Ocaña"]), (1, ["Toledo", "Madrid"]), (1, ["Toledo", "Talavera"]),
    (1, ["Ciudad Real", "Valdepeñas"]), (1, ["Ciudad Real", "Toledo"]),
    (1, ["Segovia", "Villacastín"]), (1, ["Segovia", "Cuéllar", "Valladolid"]),
    (1, ["Villacastín", "Ávila", "Salamanca"]), (1, ["Salamanca", "Medina del Campo"]),
    (1, ["Salamanca", "Zamora"]), (1, ["Salamanca", "Plasencia", "Cáceres"]), (1, ["Plasencia", "Navalmoral"]),
    (1, ["Aranda de Duero", "Peñafiel", "Valladolid"]), (1, ["Aranda de Duero", "Burgo de Osma", "Soria"]),
    (1, ["Soria", "Ágreda", "Tudela"]), (1, ["Soria", "Calatayud"]),
    (1, ["Palencia", "Aguilar de Campoo", "Torrelavega"]), (1, ["Palencia", "Sahagún", "León"]),
    (1, ["Astorga", "Ponferrada", "Lugo"]), (1, ["Ponferrada", "Ourense"]),
    (1, ["Lugo", "A Coruña"]), (1, ["Lugo", "Santiago"]), (1, ["Lugo", "Ourense"]),
    (0, ["A Coruña", "Santiago", "Vigo"]), (1, ["Vigo", "Ourense"]), (1, ["Ourense", "Verín", "Benavente"]),
    (1, ["Huelva", "Badajoz"]), (1, ["Badajoz", "Zafra"]),
    (1, ["Córdoba", "Jaén"]), (1, ["Sevilla", "Córdoba"]),
]

# --------------------------------------------------------------------------- ampliación: más pueblos y carreteras
L.update({
    "Manresa": (41.7250, 1.8260), "Vic": (41.9301, 2.2549), "Reus": (41.1561, 1.1069), "Berga": (42.1010, 1.8450),
    "Balaguer": (41.7904, 0.8119), "Alcañiz": (41.0510, -0.1330), "Caspe": (41.2330, -0.0390),
    "Calamocha": (40.9170, -1.2970), "Jaca": (42.5700, -0.5500), "Ejea de los Caballeros": (42.1270, -1.1380),
    "Estella": (42.6710, -2.0310), "Haro": (42.5750, -2.8450), "Arnedo": (42.2270, -2.1010), "Irún": (43.3390, -1.7890),
    "Eibar": (43.1840, -2.4720), "Durango": (43.1710, -2.6340), "Béjar": (40.3860, -5.7560),
    "Ciudad Rodrigo": (40.5990, -6.5350), "Toro": (41.5250, -5.3930), "Medina de Rioseco": (41.8830, -5.0430),
    "Villarcayo": (42.9300, -3.5800), "Lerma": (42.0270, -3.7640), "Salas de los Infantes": (42.0200, -3.2800),
    "Almazán": (41.4870, -2.5340), "Cervera de Pisuerga": (42.8680, -4.5040), "Guardo": (42.7900, -4.8450),
    "Riaza": (41.2610, -3.4800), "Alcalá de Henares": (40.4820, -3.3640), "Navalcarnero": (40.2890, -4.0130),
    "Arganda": (40.3010, -3.4390), "Sigüenza": (41.0670, -2.6420), "Molina de Aragón": (40.8440, -1.8870),
    "Alcázar de San Juan": (39.3900, -3.2080), "Puertollano": (38.6870, -4.1070), "Almadén": (38.7740, -4.8420),
    "Villarrobledo": (39.2670, -2.6000), "Tomelloso": (39.1560, -3.0210), "Manzanares": (38.9990, -3.3690),
    "Consuegra": (39.4600, -3.6070), "Almagro": (38.8890, -3.7100), "Alcaraz": (38.6670, -2.4850),
    "Motilla del Palancar": (39.5660, -1.9020), "Don Benito": (38.9570, -5.8620),
    "Villanueva de la Serena": (38.9730, -5.8000), "Llerena": (38.2410, -6.0150), "Almendralejo": (38.6830, -6.4070),
    "Trujillo": (39.4590, -5.8800), "Coria": (39.9870, -6.5370), "Aracena": (37.8930, -6.5650),
    "Utrera": (37.1820, -5.7810), "Osuna": (37.2380, -5.1020), "Carmona": (37.4710, -5.6460),
    "Sanlúcar": (36.7780, -6.3530), "Ronda": (36.7420, -5.1670), "Estepona": (36.4270, -5.1460),
    "Motril": (36.7500, -3.5180), "Loja": (37.1700, -4.1500), "Baeza": (37.9970, -3.4710), "Úbeda": (38.0130, -3.3700),
    "Linares": (38.0950, -3.6360), "Martos": (37.7210, -3.9730), "Montilla": (37.5870, -4.6390),
    "Puente Genil": (37.3880, -4.7690), "Pozoblanco": (38.3790, -4.8470), "Vera": (37.2440, -1.8650),
    "El Ejido": (36.7760, -2.8150), "Adra": (36.7490, -3.0220), "Cartagena": (37.6257, -0.9966),
    "Yecla": (38.6130, -1.1150), "Jumilla": (38.4730, -1.3250), "Caravaca": (38.1060, -1.8610),
    "Águilas": (37.4060, -1.5830), "Torrevieja": (37.9780, -0.6830), "Orihuela": (38.0850, -0.9440),
    "Benidorm": (38.5380, -0.1310), "Dénia": (38.8410, 0.1050), "Alcoy": (38.7050, -0.4740),
    "Xàtiva": (38.9900, -0.5200), "Vinaròs": (40.4700, 0.4750), "Morella": (40.6190, -0.1000),
    "Segorbe": (39.8530, -0.4890), "Pontevedra": (42.4310, -8.6440), "Ferrol": (43.4830, -8.2330),
    "Monforte de Lemos": (42.5230, -7.5140), "Ribadeo": (43.5330, -7.0400), "Avilés": (43.5560, -5.9220),
    "Cangas de Onís": (43.3510, -5.1290), "Laredo": (43.4100, -3.4160), "Reinosa": (43.0020, -4.1360),
})
GRANDES |= {"Cartagena", "Pontevedra", "Ferrol", "Reus", "Alcalá de Henares", "Avilés", "Orihuela", "Benidorm"}
CORREDORES += [
    (1, ["Madrid", "Alcalá de Henares", "Guadalajara"]), (2, ["Madrid", "Navalcarnero", "Talavera"]),
    (2, ["Madrid", "Arganda", "Tarancón"]), (2, ["Guadalajara", "Sigüenza", "Calatayud"]),
    (2, ["Sigüenza", "Molina de Aragón", "Teruel"]), (2, ["Madridejos", "Consuegra", "Toledo"]),
    (2, ["Madridejos", "Alcázar de San Juan", "Manzanares", "Valdepeñas"]),
    (2, ["Alcázar de San Juan", "Tomelloso", "Villarrobledo", "Albacete"]), (2, ["Alcázar de San Juan", "Mota del Cuervo"]),
    (2, ["Ciudad Real", "Puertollano", "Pozoblanco", "Córdoba"]), (2, ["Ciudad Real", "Almagro", "Manzanares"]),
    (2, ["Puertollano", "Almadén"]), (2, ["Cuenca", "Motilla del Palancar", "Albacete"]),
    (2, ["Motilla del Palancar", "Requena"]), (2, ["Segovia", "Riaza"]), (2, ["Riaza", "Aranda de Duero"]),
    (2, ["Barcelona", "Manresa", "Berga"]), (2, ["Manresa", "Igualada"]), (2, ["Barcelona", "Vic", "Girona"]),
    (2, ["Tarragona", "Reus", "Lleida"]), (2, ["Lleida", "Balaguer"]), (2, ["Zaragoza", "Caspe", "Alcañiz"]),
    (2, ["Alcañiz", "Teruel"]), (2, ["Calatayud", "Calamocha", "Teruel"]), (2, ["Huesca", "Jaca"]),
    (2, ["Tudela", "Ejea de los Caballeros"]), (2, ["Ejea de los Caballeros", "Huesca"]),
    (2, ["Pamplona", "Estella", "Logroño"]), (2, ["Haro", "Logroño"]), (2, ["Haro", "Miranda de Ebro"]),
    (2, ["Logroño", "Arnedo", "Calahorra"]), (2, ["San Sebastián", "Irún"]), (2, ["Bilbao", "Durango", "Eibar", "Tolosa"]),
    (2, ["Salamanca", "Béjar", "Plasencia"]), (2, ["Salamanca", "Ciudad Rodrigo"]), (2, ["Zamora", "Toro", "Tordesillas"]),
    (2, ["Valladolid", "Medina de Rioseco", "Benavente"]), (2, ["Burgos", "Lerma", "Aranda de Duero"]),
    (2, ["Burgos", "Villarcayo", "Bilbao"]), (2, ["Burgos", "Salas de los Infantes", "Soria"]),
    (2, ["Soria", "Almazán", "Burgo de Osma"]), (2, ["Cervera de Pisuerga", "Aguilar de Campoo"]),
    (2, ["Palencia", "Guardo", "Cervera de Pisuerga"]),
    (2, ["Mérida", "Don Benito", "Villanueva de la Serena"]), (2, ["Villanueva de la Serena", "Llerena", "Sevilla"]),
    (2, ["Cáceres", "Trujillo", "Navalmoral"]), (2, ["Mérida", "Almendralejo", "Zafra"]), (2, ["Cáceres", "Coria", "Plasencia"]),
    (2, ["Huelva", "Aracena"]), (2, ["Sevilla", "Carmona", "Écija"]), (2, ["Sevilla", "Utrera", "Jerez"]),
    (2, ["Utrera", "Osuna", "Antequera"]), (2, ["Jerez", "Sanlúcar"]), (2, ["Ronda", "Antequera"]),
    (2, ["Ronda", "Algeciras"]), (2, ["Marbella", "Estepona", "Algeciras"]), (2, ["Granada", "Loja", "Antequera"]),
    (2, ["Granada", "Motril"]), (2, ["Motril", "Adra", "El Ejido", "Almería"]), (2, ["Jaén", "Martos", "Lucena"]),
    (2, ["Jaén", "Baeza", "Úbeda"]), (2, ["Linares", "Bailén"]), (2, ["Linares", "Úbeda"]),
    (2, ["Córdoba", "Montilla", "Lucena"]), (2, ["Córdoba", "Puente Genil", "Antequera"]),
    (2, ["Huércal-Overa", "Vera"]), (2, ["Vera", "Almería"]),
    (1, ["Murcia", "Cartagena"]), (2, ["Cartagena", "Águilas", "Lorca"]), (1, ["Murcia", "Orihuela", "Torrevieja"]),
    (2, ["Orihuela", "Elche"]), (2, ["Murcia", "Caravaca"]), (2, ["Cieza", "Jumilla", "Yecla", "Villena"]),
    (2, ["Alicante", "Benidorm", "Dénia"]), (2, ["Dénia", "Gandía"]), (2, ["Alcoy", "Xàtiva"]), (2, ["Alcoy", "Alicante"]),
    (2, ["Alcoy", "Villena"]), (2, ["Xàtiva", "Valencia"]), (2, ["Xàtiva", "Almansa"]), (2, ["Castellón", "Morella"]),
    (2, ["Morella", "Alcañiz"]), (2, ["Segorbe", "Teruel"]), (2, ["Segorbe", "Sagunto"]), (2, ["Tortosa", "Vinaròs", "Castellón"]),
    (1, ["Vigo", "Pontevedra", "Santiago"]), (1, ["A Coruña", "Ferrol"]), (2, ["Ferrol", "Lugo"]), (2, ["Ribadeo", "Lugo"]),
    (2, ["Ribadeo", "Avilés"]), (2, ["Avilés", "Gijón"]), (2, ["Avilés", "Oviedo"]), (2, ["Oviedo", "Cangas de Onís"]),
    (2, ["Cangas de Onís", "Llanes"]), (2, ["Monforte de Lemos", "Lugo"]), (2, ["Monforte de Lemos", "Ourense"]),
    (2, ["Laredo", "Santander"]), (2, ["Laredo", "Castro Urdiales"]), (2, ["Reinosa", "Torrelavega"]),
    (2, ["Reinosa", "Aguilar de Campoo"]), (2, ["Albacete", "Alcaraz", "Hellín"]),
]
KMH = {0: 100, 1: 90, 2: 80, 3: 50, 4: 40}
PASO_KM = 8.0   # separación aproximada entre vértices intermedios de una carretera


def hav(a, b):
    r = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def generar():
    nodos, nombre_a_id, arcos, vistos = [], {}, [], set()

    def nuevo(lat, lon):
        nodos.append((lat, lon))
        return len(nodos) - 1

    def via(u, v, clase):
        for a, b in ((u, v), (v, u)):
            arcos.append((a, b, hav(nodos[a], nodos[b]), KMH[clase], clase))

    for nom, (la, lo) in L.items():
        nombre_a_id[nom] = nuevo(la, lo)

    # carreteras entre lugares consecutivos de cada corredor
    for clase, lugares in CORREDORES:
        for a, b in zip(lugares, lugares[1:]):
            clave = frozenset((a, b))
            if clave in vistos:
                continue
            vistos.add(clave)
            A, B = L[a], L[b]
            d_km = hav(A, B) / 1000
            k = max(1, round(d_km / PASO_KM))
            rng = random.Random(f"{a}-{b}")
            amp = min(0.04 * d_km, 2.0) / 111.0                    # curvatura suave (grados)
            f1, ph = rng.uniform(1.0, 3.0), rng.uniform(0, 6.28)
            dx, dy = B[1] - A[1], B[0] - A[0]
            norm = math.hypot(dx, dy) or 1.0
            px, py = -dy / norm, dx / norm                          # perpendicular
            prev = nombre_a_id[a]
            for i in range(1, k):
                s = i / k
                off = amp * math.sin(math.pi * s) * math.sin(2 * math.pi * f1 * s + ph)
                v = nuevo(A[0] + dy * s + py * off, A[1] + dx * s + px * off)
                via(prev, v, clase)
                prev = v
            via(prev, nombre_a_id[b], clase)

    # red urbana de las ciudades grandes: anillo de 8 vértices y radios al centro
    for nom in sorted(GRANDES):
        c = nombre_a_id[nom]
        la, lo = L[nom]
        anillo = []
        for i in range(8):
            ang = 2 * math.pi * i / 8 + 0.3
            anillo.append(nuevo(la + 0.022 * math.sin(ang), lo + 0.028 * math.cos(ang)))
        for i in range(8):
            via(anillo[i], anillo[(i + 1) % 8], 3)
            via(c, anillo[i], 3 if i % 2 == 0 else 4)

    # comprobar conectividad (todas las vías son de doble sentido)
    ady = [[] for _ in nodos]
    for u, v, *_ in arcos:
        ady[u].append(v)
    vis, cola = {0}, deque([0])
    while cola:
        x = cola.popleft()
        for y in ady[x]:
            if y not in vis:
                vis.add(y); cola.append(y)
    assert len(vis) == len(nodos), f"red no conexa: {len(vis)} de {len(nodos)} vértices"
    return nodos, arcos, nombre_a_id


def main():
    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "espana_demo")
    os.makedirs(os.path.join(raiz, "flotas"), exist_ok=True)
    nodos, arcos, ids = generar()
    with open(os.path.join(raiz, "grafo.graph"), "w") as f:
        f.write(f"{len(nodos)} {len(arcos)}\n")
        for la, lo in nodos:
            f.write(f"{la:.6f} {lo:.6f}\n")
        for u, v, d, k, c in arcos:
            f.write(f"{u} {v} {d:.2f} {k:.1f} {c}\n")

    def p(n):
        return {"lat": round(L[n][0], 4), "lon": round(L[n][1], 4)}

    bases = [("B1", "Madrid"), ("B2", "Barcelona"), ("B3", "Sevilla"), ("B4", "Valencia"), ("B5", "Bilbao"),
             ("B6", "Zaragoza"), ("B7", "Murcia"), ("B8", "A Coruña")]
    hospitales = ["Madrid", "Barcelona", "Sevilla", "Valencia", "Bilbao", "Zaragoza", "Murcia", "Valladolid", "Málaga", "A Coruña"]
    region = {
        "nombre": "España peninsular (DEMO ficticia: autovías aproximadas entre ciudades)",
        "ficticio": True,
        "mapa_internet": True,
        "descripcion": ("Red viaria FICTICIA generada por scripts/generar_espana.py: tramos rectos entre ciudades y pueblos reales "
                        "siguiendo a grandes rasgos las autovías. Las carreteras NO son reales y las coordenadas son aproximadas. "
                        "Usad scripts/descargar_osm.py para datos reales de OpenStreetMap."),
        "umbral_acceso_m": 5000,
        "centro": [40.0, -3.0], "zoom": 6,
        "zonas": [{"nombre": n, **p(n)} for n in sorted(GRANDES | {"Calatayud", "Antequera", "Lorca"})],
        "bases": [{"id": i, "nombre": f"Base {n}", **p(n)} for i, n in bases],
        "hospitales": [{"id": f"H{i + 1}", "nombre": f"Hospital ({n}) — ubicación aproximada", **p(n)}
                       for i, n in enumerate(hospitales)],
    }
    with open(os.path.join(raiz, "region.json"), "w", encoding="utf-8") as f:
        json.dump(region, f, ensure_ascii=False, indent=2)

    # flota: 3 ambulancias en sus bases y 5 en la calle (fijas) + 14 en ronda por las carreteras (en movimiento)
    en_base = [("A01", "B1", "Madrid"), ("A02", "B2", "Barcelona"), ("A03", "B3", "Sevilla")]
    en_calle = [("A04", "B1", "Valdepeñas"), ("A05", "B6", "Calatayud"), ("A06", "B1", "Medina del Campo"),
                ("A07", "B3", "Antequera"), ("A08", "B7", "Lorca")]
    # circuitos locales cerrados (cada uno recorre carreteras distintas de ida y de vuelta)
    rondas = [("A09", ["Madrid", "Alcalá de Henares", "Guadalajara"], 0.00),
              ("A10", ["Madrid", "Toledo", "Ocaña", "Aranjuez"], 0.40),
              ("A11", ["Sevilla", "Utrera", "Jerez"], 0.10),
              ("A12", ["Barcelona", "Manresa", "Igualada"], 0.55),
              ("A13", ["Valencia", "Xàtiva", "Almansa", "Gandía"], 0.25),
              ("A14", ["Bilbao", "Durango", "Eibar", "Tolosa", "Vitoria"], 0.80),
              ("A15", ["Granada", "Loja", "Antequera"], 0.45),
              ("A16", ["Badajoz", "Mérida", "Zafra"], 0.15),
              ("A17", ["Murcia", "Orihuela", "Elche"], 0.70),
              ("A18", ["Oviedo", "Avilés", "Gijón"], 0.30),
              ("A19", ["Valladolid", "Medina de Rioseco", "Benavente", "Zamora", "Tordesillas"], 0.60),
              ("A20", ["Ciudad Real", "Almagro", "Manzanares", "Valdepeñas"], 0.90),
              ("A21", ["Zaragoza", "Huesca", "Ejea de los Caballeros", "Tudela"], 0.20),
              ("A22", ["Córdoba", "Puente Genil", "Antequera", "Lucena"], 0.65)]

    def base_cercana(n):
        return min(bases, key=lambda b: hav(L[b[1]], L[n]))[0]

    amb = [{"id": i, "base": b, "ubicacion": f"En la base de {n}", **p(n), "vel_kmh": 90} for i, b, n in en_base]
    amb += [{"id": i, "base": b, "ubicacion": f"En la calle, en {n}", **p(n), "vel_kmh": 90} for i, b, n in en_calle]
    for i, lugares, fase in rondas:
        amb.append({"id": i, "base": base_cercana(lugares[0]), "ubicacion": f"En ronda: {' → '.join(lugares)} → {lugares[0]}",
                    **p(lugares[0]), "vel_kmh": 45,
                    "movimiento": {"puntos": [[round(L[n][0], 5), round(L[n][1], 5)] for n in lugares], "fase": fase,
                                   "circular": True}})
    flota = {"nombre": "Flota estándar (3 en bases, 5 en la calle, 14 en ronda)",
             "descripcion": "3 ambulancias estacionadas en sus bases, 5 fijas en la calle (pueblos y ciudades distintos) y 12 "
                            "en movimiento, circulando de ida y vuelta por las carreteras. Posiciones aproximadas.",
             "ambulancias": amb}
    with open(os.path.join(raiz, "flotas", "estandar.json"), "w", encoding="utf-8") as f:
        json.dump(flota, f, ensure_ascii=False, indent=2)
    print(f"{raiz}: {len(nodos)} vértices, {len(arcos)} arcos (FICTICIO), {len(bases)} bases, {len(amb)} ambulancias")


if __name__ == "__main__":
    main()
