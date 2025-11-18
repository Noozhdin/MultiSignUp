from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, date
import asyncio
import httpx
import json
import re
import imaplib
import email
from email.header import decode_header
import base64
from cryptography.fernet import Fernet
import random
import string
import csv
from io import StringIO, BytesIO

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_USER_ID = os.environ.get('TELEGRAM_USER_ID')
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# Encryption key for passwords (use fixed key for consistency)
import hashlib
ENCRYPTION_KEY = base64.urlsafe_b64encode(hashlib.sha256(b'my_fixed_encryption_key_for_app').digest())
cipher_suite = Fernet(ENCRYPTION_KEY)

# Cyrillic to Latin transliteration mapping
CYRILLIC_TO_LATIN = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh',
    'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o',
    'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
    'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'Yo', 'Ж': 'Zh',
    'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N', 'О': 'O',
    'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U', 'Ф': 'F', 'Х': 'Kh', 'Ц': 'Ts',
    'Ч': 'Ch', 'Ш': 'Sh', 'Щ': 'Shch', 'Ъ': '', 'Ы': 'Y', 'Ь': '', 'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
}

def transliterate_cyrillic(text: str) -> str:
    """Convert Cyrillic text to Latin characters"""
    result = ""
    for char in text:
        if char in CYRILLIC_TO_LATIN:
            result += CYRILLIC_TO_LATIN[char]
        else:
            result += char
    return result

# Country data with addresses - EXPANDED
COUNTRIES_DATA = {
    "US": {
        "name": "United States",
        "cities": {
            "New York": {"zip": "10001", "streets": ["5th Avenue", "Broadway", "Wall Street", "Madison Avenue", "Park Avenue", "Lexington Avenue", "Times Square", "Central Park West"]},
            "Los Angeles": {"zip": "90210", "streets": ["Hollywood Boulevard", "Sunset Strip", "Rodeo Drive", "Venice Beach", "Melrose Avenue", "Santa Monica Boulevard", "Wilshire Boulevard", "Beverly Hills"]},
            "Chicago": {"zip": "60601", "streets": ["Michigan Avenue", "State Street", "Lake Shore Drive", "LaSalle Street", "Rush Street", "North Clark Street", "Lincoln Avenue", "Wabash Avenue"]},
            "Houston": {"zip": "77001", "streets": ["Main Street", "Richmond Avenue", "Westheimer Road", "Kirby Drive", "Memorial Drive", "Post Oak Boulevard", "Fannin Street", "Travis Street"]},
            "Phoenix": {"zip": "85001", "streets": ["Central Avenue", "Camelback Road", "Indian School Road", "Thomas Road", "McDowell Road", "Van Buren Street", "Roosevelt Street", "Washington Street"]},
            "Philadelphia": {"zip": "19101", "streets": ["Market Street", "Broad Street", "Chestnut Street", "Walnut Street", "Arch Street", "Race Street", "Spring Garden Street", "Girard Avenue"]},
            "San Antonio": {"zip": "78201", "streets": ["Commerce Street", "Houston Street", "Flores Street", "San Pedro Avenue", "Broadway", "Alamo Street", "King William Street", "South Alamo"]},
            "San Diego": {"zip": "92101", "streets": ["Broadway", "Harbor Drive", "University Avenue", "Balboa Park", "Mission Boulevard", "Pacific Beach Drive", "La Jolla Boulevard", "Coronado Bridge"]},
            "Dallas": {"zip": "75201", "streets": ["Main Street", "Commerce Street", "Elm Street", "McKinney Avenue", "Ross Avenue", "Live Oak Street", "Griffin Street", "Ervay Street"]},
            "San Jose": {"zip": "95101", "streets": ["First Street", "Santa Clara Street", "Market Street", "Park Avenue", "The Alameda", "Bascom Avenue", "Meridian Avenue", "Winchester Boulevard"]},
            "Austin": {"zip": "78701", "streets": ["Congress Avenue", "6th Street", "South by Southwest", "Red River Street", "Rainey Street", "East 6th Street", "Guadalupe Street", "Lamar Boulevard"]},
            "Fort Worth": {"zip": "76101", "streets": ["Main Street", "Sundance Square", "Commerce Street", "Calhoun Street", "Lancaster Avenue", "Berry Street", "Camp Bowie Boulevard", "University Drive"]},
            "Columbus": {"zip": "43215", "streets": ["High Street", "Broad Street", "Main Street", "Gay Street", "Spring Street", "Long Street", "Third Street", "Fourth Street"]},
            "Charlotte": {"zip": "28202", "streets": ["Tryon Street", "Trade Street", "Church Street", "College Street", "Davidson Street", "Mint Street", "Graham Street", "Stonewall Street"]},
            "Indianapolis": {"zip": "46204", "streets": ["Washington Street", "Meridian Street", "Pennsylvania Street", "Illinois Street", "Delaware Street", "Alabama Street", "New Jersey Street", "Capitol Avenue"]},
            "Seattle": {"zip": "98101", "streets": ["Pike Street", "Pine Street", "Madison Street", "Spring Street", "Seneca Street", "University Street", "Union Street", "Cherry Street"]},
            "Denver": {"zip": "80202", "streets": ["16th Street", "17th Street", "18th Street", "19th Street", "20th Street", "21st Street", "22nd Street", "23rd Street"]},
            "Washington": {"zip": "20001", "streets": ["Pennsylvania Avenue", "Constitution Avenue", "Independence Avenue", "K Street", "L Street", "M Street", "N Street", "Connecticut Avenue"]},
            "Boston": {"zip": "02101", "streets": ["Washington Street", "Tremont Street", "Boylston Street", "Newbury Street", "Commonwealth Avenue", "Beacon Street", "Charles Street", "State Street"]},
            "Nashville": {"zip": "37201", "streets": ["Broadway", "2nd Avenue", "Church Street", "Union Street", "Commerce Street", "4th Avenue", "5th Avenue", "6th Avenue"]}
        }
    },
    "GB": {
        "name": "United Kingdom",
        "cities": {
            "London": {"zip": "SW1A 1AA", "streets": ["Oxford Street", "Regent Street", "Bond Street", "Piccadilly", "Baker Street", "King's Road", "Carnaby Street", "Portobello Road"]},
            "Manchester": {"zip": "M1 1AA", "streets": ["Market Street", "Deansgate", "King Street", "Cross Street", "Albert Square", "Princess Street", "Portland Street", "Piccadilly"]},
            "Birmingham": {"zip": "B1 1AA", "streets": ["New Street", "Corporation Street", "High Street", "Bull Street", "Colmore Row", "Temple Street", "Steelhouse Lane", "Digbeth"]},
            "Glasgow": {"zip": "G1 1AA", "streets": ["Buchanan Street", "Sauchiehall Street", "Argyle Street", "Ingram Street", "Royal Exchange Square", "Queen Street", "Union Street", "Gordon Street"]},
            "Liverpool": {"zip": "L1 1AA", "streets": ["Church Street", "Lord Street", "Bold Street", "Mathew Street", "Water Street", "Dale Street", "Castle Street", "Whitechapel"]},
            "Edinburgh": {"zip": "EH1 1AA", "streets": ["Princes Street", "George Street", "Royal Mile", "Rose Street", "Lothian Road", "Leith Walk", "Morningside Road", "Bruntsfield Place"]},
            "Leeds": {"zip": "LS1 1AA", "streets": ["Briggate", "Headrow", "Boar Lane", "Commercial Street", "King Street", "Park Row", "Wellington Street", "Call Lane"]},
            "Sheffield": {"zip": "S1 1AA", "streets": ["Fargate", "High Street", "Church Street", "The Moor", "Division Street", "West Street", "Carver Street", "Pinstone Street"]},
            "Bristol": {"zip": "BS1 1AA", "streets": ["Cabot Circus", "Broadmead", "Park Street", "Whiteladies Road", "Gloucester Road", "North Street", "East Street", "West Street"]},
            "Cardiff": {"zip": "CF1 1AA", "streets": ["Queen Street", "St. Mary Street", "The Hayes", "High Street", "Castle Street", "Duke Street", "Mill Lane", "Wharton Street"]},
            "Newcastle": {"zip": "NE1 1AA", "streets": ["Northumberland Street", "Grey Street", "Grainger Street", "Collingwood Street", "Blackett Street", "Clayton Street", "Dean Street", "Pilgrim Street"]},
            "Nottingham": {"zip": "NG1 1AA", "streets": ["Market Square", "King Street", "Queen Street", "Long Row", "Wheeler Gate", "Bridlesmith Gate", "Clumber Street", "Milton Street"]},
            "Leicester": {"zip": "LE1 1AA", "streets": ["High Street", "Gallowtree Gate", "Granby Street", "Belgrave Gate", "Charles Street", "Humberstone Gate", "Haymarket", "Silver Street"]},
            "Coventry": {"zip": "CV1 1AA", "streets": ["Broadgate", "High Street", "Hertford Street", "Much Park Street", "Trinity Street", "Hales Street", "West Orchard", "Corporation Street"]},
            "Hull": {"zip": "HU1 1AA", "streets": ["Whitefriargate", "King Edward Street", "Prospect Street", "Ferensway", "Jameson Street", "Trinity House Lane", "Scale Lane", "High Street"]},
            "Bradford": {"zip": "BD1 1AA", "streets": ["Broadway", "Westgate", "Godwin Street", "Sunbridge Road", "Manningham Lane", "Great Horton Road", "Thornton Road", "Leeds Road"]},
            "Plymouth": {"zip": "PL1 1AA", "streets": ["Royal Parade", "Armada Way", "Old Town Street", "New George Street", "Cornwall Street", "Union Street", "Mutley Plain", "North Hill"]},
            "Wolverhampton": {"zip": "WV1 1AA", "streets": ["Queen Square", "Victoria Street", "Darlington Street", "Lichfield Street", "Cleveland Street", "Waterloo Road", "Penn Road", "Tettenhall Road"]},
            "Stoke-on-Trent": {"zip": "ST1 1AA", "streets": ["Hanley High Street", "Piccadilly", "Trinity Street", "Marsh Street", "Stafford Street", "London Road", "Leek Road", "Newcastle Street"]},
            "Derby": {"zip": "DE1 1AA", "streets": ["St. Peters Street", "Iron Gate", "Sadler Gate", "East Street", "Green Lane", "Babington Lane", "Friar Gate", "Ashbourne Road"]}
        }
    },
    "DE": {
        "name": "Germany",
        "cities": {
            "Berlin": {"zip": "10115", "streets": ["Unter den Linden", "Friedrichstraße", "Potsdamer Platz", "Kurfürstendamm", "Alexanderplatz", "Hackescher Markt", "Prenzlauer Berg", "Kreuzberg"]},
            "Munich": {"zip": "80331", "streets": ["Marienplatz", "Maximilianstraße", "Sendlinger Straße", "Leopoldstraße", "Ludwigstraße", "Theatinerstraße", "Residenzstraße", "Frauenstraße"]},
            "Hamburg": {"zip": "20095", "streets": ["Mönckebergstraße", "Spitalerstraße", "Jungfernstieg", "Reeperbahn", "Große Freiheit", "Speicherstadt", "HafenCity", "Alster"]},
            "Cologne": {"zip": "50667", "streets": ["Schildergasse", "Hohe Straße", "Breite Straße", "Ehrenstraße", "Mittelstraße", "Neumarkt", "Heumarkt", "Rudolfplatz"]},
            "Frankfurt": {"zip": "60311", "streets": ["Zeil", "Kaiserstraße", "Roßmarkt", "Hauptwache", "Goethestraße", "Schillerstraße", "Berger Straße", "Sachsenhausen"]},
            "Stuttgart": {"zip": "70173", "streets": ["Königstraße", "Calwer Straße", "Schulstraße", "Marktplatz", "Schlossplatz", "Stuttgarter Straße", "Rotebühlstraße", "Neckarstraße"]},
            "Düsseldorf": {"zip": "40213", "streets": ["Königsallee", "Schadowstraße", "Flinger Straße", "Bolkerstraße", "Immermannstraße", "Graf-Adolf-Straße", "Friedrichstraße", "Berliner Allee"]},
            "Dortmund": {"zip": "44135", "streets": ["Westenhellweg", "Kleppingstraße", "Kampstraße", "Hansastraße", "Münsterstraße", "Rheinische Straße", "Steinstraße", "Hoher Wall"]},
            "Essen": {"zip": "45127", "streets": ["Kettwiger Straße", "Limbecker Straße", "Rüttenscheider Straße", "Alfredstraße", "Huyssenallee", "Gladbecker Straße", "Steeler Straße", "Frohnhauser Straße"]},
            "Leipzig": {"zip": "04109", "streets": ["Petersstraße", "Grimmaische Straße", "Nikolaistraße", "Augustusplatz", "Roßplatz", "Thomaskirchhof", "Marktplatz", "Hainstraße"]},
            "Bremen": {"zip": "28195", "streets": ["Obernstraße", "Sögestraße", "Lloydstraße", "Schlachte", "Böttcherstraße", "Schnoor", "Martinistraße", "Domsheide"]},
            "Dresden": {"zip": "01067", "streets": ["Prager Straße", "Wilsdruffer Straße", "Hauptstraße", "Königstraße", "Schloßstraße", "Münzgasse", "Frauenstraße", "Postplatz"]},
            "Hanover": {"zip": "30159", "streets": ["Georgstraße", "Bahnhofstraße", "Karmarschstraße", "Lister Meile", "Limmerstraße", "Vahrenwalder Straße", "Hildesheimer Straße", "Podbielskistraße"]},
            "Nuremberg": {"zip": "90403", "streets": ["Königstraße", "Kaiserstraße", "Hauptmarkt", "Ludwigsplatz", "Breite Gasse", "Karolinenstraße", "Pegnitzstraße", "Fürther Straße"]},
            "Duisburg": {"zip": "47051", "streets": ["Königstraße", "Düsseldorfer Straße", "Steinsche Gasse", "Claubergstraße", "Mülheimer Straße", "Wanheimerstraße", "Ruhrstraße", "Bismarckstraße"]},
            "Bochum": {"zip": "44787", "streets": ["Kortumstraße", "Huestraße", "Massenbergstraße", "Wittener Straße", "Castroper Straße", "Alleestraße", "Universitätsstraße", "Querenburger Straße"]},
            "Wuppertal": {"zip": "42103", "streets": ["Herzogstraße", "Poststraße", "Kaiserstraße", "Luisenstraße", "Friedrich-Ebert-Straße", "Barmer Straße", "Elberfelder Straße", "Katernberger Straße"]},
            "Bielefeld": {"zip": "33602", "streets": ["Bahnhofstraße", "Niederwall", "Obernstraße", "Artur-Ladebeck-Straße", "August-Bebel-Straße", "Teutoburger Straße", "Detmolder Straße", "Herforder Straße"]},
            "Bonn": {"zip": "53111", "streets": ["Poststraße", "Sternstraße", "Markt", "Bertha-von-Suttner-Platz", "Bonngasse", "Remigiusstraße", "Kaiserstraße", "Friedensplatz"]},
            "Münster": {"zip": "48143", "streets": ["Prinzipalmarkt", "Ludgeristraße", "Salzstraße", "Roggenmarkt", "Lambertistraße", "Bült", "Wolbecker Straße", "Warendorfer Straße"]}
        }
    },
    "FR": {
        "name": "France",
        "cities": {
            "Paris": {"zip": "75001", "streets": ["Champs-Élysées", "Rue de Rivoli", "Boulevard Saint-Germain", "Rue de la Paix", "Avenue Montaigne", "Rue du Faubourg Saint-Honoré", "Boulevard Haussmann", "Rue Saint-Antoine"]},
            "Lyon": {"zip": "69001", "streets": ["Rue de la République", "Rue Victor Hugo", "Rue Mercière", "Rue du Président Édouard Herriot", "Rue Garibaldi", "Cours Lafayette", "Boulevard de la Croix-Rousse", "Rue Paul Bert"]},
            "Marseille": {"zip": "13001", "streets": ["La Canebière", "Rue Saint-Ferréol", "Rue Paradis", "Cours Julien", "Rue de la République", "Boulevard Longchamp", "Rue Sainte", "Avenue du Prado"]},
            "Toulouse": {"zip": "31000", "streets": ["Rue d'Alsace-Lorraine", "Rue de Metz", "Rue Saint-Rome", "Place du Capitole", "Rue du Taur", "Rue Croix-Baragnon", "Rue des Arts", "Rue Pharaon"]},
            "Nice": {"zip": "06000", "streets": ["Avenue Jean Médecin", "Rue Masséna", "Promenade des Anglais", "Cours Saleya", "Rue Gioffredo", "Boulevard Victor Hugo", "Rue de France", "Avenue de Verdun"]},
            "Nantes": {"zip": "44000", "streets": ["Rue Crébillon", "Rue de la Fosse", "Rue du Calvaire", "Cours des 50 Otages", "Rue Scribe", "Rue de Strasbourg", "Rue de Verdun", "Rue des Halles"]},
            "Strasbourg": {"zip": "67000", "streets": ["Rue du 22 Novembre", "Rue des Grandes Arcades", "Place Kléber", "Rue des Francs-Bourgeois", "Rue Mercière", "Rue de la Mésange", "Rue de la Haute-Montée", "Rue du Dôme"]},
            "Montpellier": {"zip": "34000", "streets": ["Rue de la Loge", "Rue Foch", "Place de la Comédie", "Rue de l'Ancien Courrier", "Rue Saint-Guilhem", "Rue de la Carbonnerie", "Rue Jacques Cœur", "Rue des Trésoriers de France"]},
            "Bordeaux": {"zip": "33000", "streets": ["Rue Sainte-Catherine", "Cours de l'Intendance", "Rue Esprit-des-Lois", "Rue Porte-Dijeaux", "Rue Vital-Carles", "Cours Victor Hugo", "Rue Judaïque", "Rue des Remparts"]},
            "Lille": {"zip": "59000", "streets": ["Rue Neuve", "Rue de Béthune", "Rue Nationale", "Rue de la Monnaie", "Rue Faidherbe", "Rue de Paris", "Rue Esquermoise", "Rue de la Grande-Chaussée"]},
            "Rennes": {"zip": "35000", "streets": ["Rue Le Bastard", "Rue de la Monnaie", "Rue Saint-Michel", "Rue du Calvaire", "Rue Vasselot", "Rue d'Orléans", "Rue de Nemours", "Rue Rallier-du-Baty"]},
            "Reims": {"zip": "51100", "streets": ["Rue de Vesle", "Rue Condorcet", "Rue de Talleyrand", "Rue Carnot", "Rue de l'Étape", "Rue du Cadran-Saint-Pierre", "Rue de Mars", "Rue Chanzy"]},
            "Le Havre": {"zip": "76600", "streets": ["Rue de Paris", "Boulevard de Strasbourg", "Rue Thiers", "Rue Voltaire", "Rue Racine", "Rue Bernardin-de-Saint-Pierre", "Rue Jules-Siegfried", "Rue Casimir-Delavigne"]},
            "Saint-Étienne": {"zip": "42000", "streets": ["Rue de la République", "Rue du Général-Foy", "Rue Gambetta", "Rue Michelet", "Rue Roannelle", "Rue des Martyrs-de-Vingré", "Rue Marengo", "Rue Président-Wilson"]},
            "Toulon": {"zip": "83000", "streets": ["Boulevard de Strasbourg", "Rue d'Alger", "Rue Jean-Jaurès", "Rue Anatole-France", "Rue de la République", "Rue Hoche", "Rue Picot", "Rue Berthelot"]},
            "Grenoble": {"zip": "38000", "streets": ["Rue Félix-Poulat", "Rue de la République", "Rue Alsace-Lorraine", "Grande-Rue", "Rue Thiers", "Rue Brocherie", "Rue Lafayette", "Rue Blanchard"]},
            "Dijon": {"zip": "21000", "streets": ["Rue de la Liberté", "Rue du Bourg", "Rue des Forges", "Rue Verrerie", "Rue Musette", "Rue Monge", "Rue Chabot-Charny", "Rue Piron"]},
            "Angers": {"zip": "49000", "streets": ["Rue Saint-Laud", "Rue Lenepveu", "Rue des Lices", "Rue Chaussée-Saint-Pierre", "Rue Plantagenet", "Rue Saint-Aubin", "Rue Bressigny", "Rue du Mail"]},
            "Nîmes": {"zip": "30000", "streets": ["Boulevard Victor-Hugo", "Rue de la République", "Rue Général-Perrier", "Rue de l'Aspic", "Rue Régale", "Rue Fresque", "Rue Auguste", "Rue des Marchands"]},
            "Villeurbanne": {"zip": "69100", "streets": ["Rue de la République", "Cours Émile-Zola", "Rue du 4-Août-1789", "Rue Anatole-France", "Rue Michel-Servet", "Rue Racine", "Rue Henri-Barbusse", "Rue Paul-Verlaine"]}
        }
    },
    "IT": {
        "name": "Italy",
        "cities": {
            "Rome": {"zip": "00100", "streets": ["Via del Corso", "Via Nazionale", "Via Veneto", "Via dei Condotti", "Via del Tritone", "Via Frattina", "Via Borgognona", "Via Sistina"]},
            "Milan": {"zip": "20121", "streets": ["Via Montenapoleone", "Corso Buenos Aires", "Via Torino", "Via Dante", "Corso di Porta Ticinese", "Via Brera", "Via Solferino", "Via Manzoni"]},
            "Naples": {"zip": "80100", "streets": ["Via Toledo", "Via Chiaia", "Spaccanapoli", "Via dei Tribunali", "Via San Gregorio Armeno", "Via Caracciolo", "Via Partenope", "Via Mergellina"]},
            "Turin": {"zip": "10121", "streets": ["Via Roma", "Via Po", "Via Garibaldi", "Via Pietro Micca", "Via Lagrange", "Via Accademia delle Scienze", "Via Cavour", "Via Nizza"]},
            "Palermo": {"zip": "90100", "streets": ["Via Maqueda", "Via Ruggiero Settimo", "Corso Vittorio Emanuele", "Via Roma", "Via Libertà", "Via Dante", "Via Principe di Belmonte", "Via Notarbartolo"]},
            "Genoa": {"zip": "16121", "streets": ["Via del Campo", "Via Balbi", "Via Garibaldi", "Via del Portello", "Via Cairoli", "Via Roma", "Via Colombo", "Via Gramsci"]},
            "Bologna": {"zip": "40121", "streets": ["Via Indipendenza", "Via Rizzoli", "Via Ugo Bassi", "Via Zamboni", "Via delle Belle Arti", "Via Farini", "Via Mascarella", "Via Santo Stefano"]},
            "Florence": {"zip": "50100", "streets": ["Via de' Tornabuoni", "Via del Corso", "Via Roma", "Via Calzaiuoli", "Via Por Santa Maria", "Via Ghibellina", "Via Santo Spirito", "Via Maggio"]},
            "Bari": {"zip": "70100", "streets": ["Via Sparano", "Corso Cavour", "Via Argiro", "Via Melo", "Via Dante", "Via Piccinni", "Via Quintino Sella", "Via Re David"]},
            "Catania": {"zip": "95100", "streets": ["Via Etnea", "Corso Italia", "Via Umberto", "Via Garibaldi", "Via Crociferi", "Via Teatro Massimo", "Via Androne", "Via Plebiscito"]},
            "Venice": {"zip": "30100", "streets": ["Strada Nova", "Ruga degli Spezieri", "Calle Larga XXII Marzo", "Ruga Rialto", "Calle del Forno", "Fondamenta delle Zattere", "Riva degli Schiavoni", "Calle Vallaresso"]},
            "Verona": {"zip": "37121", "streets": ["Via Mazzini", "Corso Porta Nuova", "Via Cappello", "Via Roma", "Corso Cavour", "Via Stella", "Via Pallone", "Via Oberdan"]},
            "Messina": {"zip": "98100", "streets": ["Via Garibaldi", "Corso Cavour", "Via Tommaso Cannizzaro", "Via I Settembre", "Via Cardines", "Via La Farina", "Via Placida", "Via Risorgimento"]},
            "Padua": {"zip": "35100", "streets": ["Via Roma", "Via del Santo", "Via Zabarella", "Via Dante", "Via Altinate", "Via Vandelli", "Via Belzoni", "Via Manin"]},
            "Trieste": {"zip": "34100", "streets": ["Via Carducci", "Corso Italia", "Via Ghega", "Via Rossini", "Via Mazzini", "Via Battisti", "Via del Teatro Romano", "Via Diaz"]},
            "Taranto": {"zip": "74100", "streets": ["Via Duomo", "Via Garibaldi", "Via Mazzini", "Via Cavour", "Via Dante", "Via Roma", "Via Pitagora", "Via Aristosseno"]},
            "Brescia": {"zip": "25100", "streets": ["Via Mazzini", "Corso Zanardelli", "Via Gramsci", "Via Trieste", "Via Musei", "Via Fratelli Bronzetti", "Via Benedetto Croce", "Via Pace"]},
            "Prato": {"zip": "59100", "streets": ["Via Ricasoli", "Via Garibaldi", "Via Mazzoni", "Via Magnolfi", "Via Cairoli", "Via Convenevole", "Via Ferrucci", "Via Roma"]},
            "Modena": {"zip": "41100", "streets": ["Via Emilia", "Corso Duomo", "Via Farini", "Via del Taglio", "Via Ganaceto", "Via Giardini", "Via Canaletto", "Via Vignolese"]},
            "Reggio Calabria": {"zip": "89100", "streets": ["Corso Garibaldi", "Via Giudecca", "Via Tommaso Campanella", "Via Aschenez", "Via Vollaro", "Via Palamolla", "Via Fata Morgana", "Via Marina"]}
        }
    },
    "ES": {
        "name": "Spain",
        "cities": {
            "Madrid": {"zip": "28001", "streets": ["Gran Vía", "Calle de Alcalá", "Paseo de la Castellana", "Calle de Serrano", "Calle de Goya", "Calle de Velázquez", "Calle de Princesa", "Calle Mayor"]},
            "Barcelona": {"zip": "08001", "streets": ["Las Ramblas", "Passeig de Gràcia", "Carrer de Pelai", "Carrer de Balmes", "Carrer de Muntaner", "Carrer de Pau Claris", "Carrer de Roger de Llúria", "Carrer de Valencia"]},
            "Valencia": {"zip": "46001", "streets": ["Calle Colón", "Calle de la Paz", "Calle Poeta Querol", "Calle Xàtiva", "Calle Salamanca", "Calle Russafa", "Calle Sueca", "Calle Sorní"]},
            "Seville": {"zip": "41001", "streets": ["Calle Sierpes", "Avenida de la Constitución", "Calle Tetuán", "Calle Velázquez", "Calle Asunción", "Calle Campana", "Calle Cuna", "Calle Francos"]},
            "Zaragoza": {"zip": "50001", "streets": ["Calle Alfonso I", "Paseo de la Independencia", "Calle Don Jaime I", "Calle del Coso", "Calle de San Miguel", "Calle de Espoz y Mina", "Calle Manifestación", "Calle Contamina"]},
            "Málaga": {"zip": "29001", "streets": ["Calle Larios", "Calle Nueva", "Alameda Principal", "Calle Compañía", "Calle Granada", "Calle Especerías", "Calle Strachan", "Calle Carretería"]},
            "Murcia": {"zip": "30001", "streets": ["Gran Vía", "Calle Trapería", "Calle Platería", "Calle de la Merced", "Calle Jaime I", "Calle Frenería", "Calle Santo Domingo", "Calle Sagasta"]},
            "Palma": {"zip": "07001", "streets": ["Passeig des Born", "Carrer de Sant Miquel", "Avinguda Jaume III", "Carrer del Sindicat", "Carrer de la Unió", "Carrer de Can Campaner", "Carrer de Sant Domingo", "Carrer de Conquistador"]},
            "Las Palmas": {"zip": "35001", "streets": ["Calle Triana", "Calle Mayor de Triana", "Avenida Mesa y López", "Calle Perdomo", "Calle Bravo Murillo", "Calle León y Castillo", "Calle Nicolás Estévanez", "Calle Domingo J. Manrique"]},
            "Bilbao": {"zip": "48001", "streets": ["Gran Vía", "Calle Iparraguirre", "Calle Ledesma", "Calle Rodríguez Arias", "Calle Licenciado Poza", "Calle Gardoki", "Calle Elcano", "Calle Henao"]},
            "Alicante": {"zip": "03001", "streets": ["Avenida de Alfonso X El Sabio", "Calle Mayor", "Rambla de Méndez Núñez", "Calle San Fernando", "Calle Castaños", "Calle Jorge Juan", "Calle Gravina", "Calle General Primo de Rivera"]},
            "Córdoba": {"zip": "14001", "streets": ["Calle Cruz Conde", "Ronda de Isasa", "Calle José Zorrilla", "Calle Gondomar", "Calle Claudio Marcelo", "Calle Capitulares", "Calle Cardenal Herrero", "Calle Torrijos"]},
            "Valladolid": {"zip": "47001", "streets": ["Calle Santiago", "Calle Teresa Gil", "Calle Libertad", "Calle Duque de la Victoria", "Calle Ferrari", "Calle Constitución", "Calle Platerías", "Calle Mantería"]},
            "Vigo": {"zip": "36201", "streets": ["Calle Príncipe", "Calle Urzáiz", "Calle Colón", "Calle Velázquez Moreno", "Calle García Olloqui", "Calle Gran Vía", "Calle Policarpo Sanz", "Calle Elduayen"]},
            "Gijón": {"zip": "33201", "streets": ["Calle Corrida", "Calle Jovellanos", "Calle Instituto", "Calle Cabrales", "Calle Munuza", "Calle Caridad", "Calle Capua", "Calle Fernández Vallín"]},
            "Hospitalet de Llobregat": {"zip": "08901", "streets": ["Avenida del Torrent Gornal", "Rambla de la Marina", "Carrer de Collblanc", "Carrer de la Tecnologia", "Carrer de Santa Eulàlia", "Carrer de Josep Tarradellas", "Carrer de Ciències", "Carrer de Medicina"]},
            "Vitoria-Gasteiz": {"zip": "01001", "streets": ["Calle Dato", "Calle Independencia", "Calle Postas", "Calle Correría", "Calle Herrería", "Calle Pintorería", "Calle Cuchillería", "Calle Nueva Dentro"]},
            "A Coruña": {"zip": "15001", "streets": ["Calle Real", "Calle del Orzán", "Calle Juana de Vega", "Calle de la Barrera", "Calle Galera", "Calle Estrella", "Calle Riego de Agua", "Calle Panaderas"]},
            "Granada": {"zip": "18001", "streets": ["Calle Reyes Católicos", "Gran Vía de Colón", "Calle Recogidas", "Calle Acera del Darro", "Calle Elvira", "Calle Alhamar", "Calle Alhóndiga", "Calle Zacatín"]},
            "Elche": {"zip": "03202", "streets": ["Calle Corredora", "Calle Filet de Fora", "Calle Mayor", "Calle Diagonal del Palau", "Calle Pont dels Ortissos", "Calle Alemania", "Calle Italia", "Calle Curtidores"]}
        }
    },
    "RU": {
        "name": "Russia",
        "cities": {
            "Moscow": {"zip": "101000", "streets": ["Тверская улица", "Арбат", "Новый Арбат", "Красная площадь", "Кутузовский проспект", "Ленинский проспект", "Садовое кольцо", "Бульварное кольцо"]},
            "Saint Petersburg": {"zip": "190000", "streets": ["Невский проспект", "Большая Морская", "Литейный проспект", "Владимирский проспект", "Загородный проспект", "Лиговский проспект", "Каменноостровский проспект", "Московский проспект"]},
            "Novosibirsk": {"zip": "630000", "streets": ["Красный проспект", "Ленина", "Димитрова", "Державина", "Гоголя", "Крылова", "Фрунзе", "Челюскинцев"]},
            "Yekaterinburg": {"zip": "620000", "streets": ["Ленина", "8 Марта", "Малышева", "Вайнера", "Куйбышева", "Московская", "Шарташская", "Белинского"]},
            "Nizhny Novgorod": {"zip": "603000", "streets": ["Большая Покровская", "Горького", "Минина", "Белинского", "Ульянова", "Советская", "Коминтерна", "Рождественская"]},
            "Kazan": {"zip": "420000", "streets": ["Баумана", "Петербургская", "Пушкина", "Татарстан", "Декабристов", "Горького", "Чернышевского", "Габдуллы Тукая"]},
            "Chelyabinsk": {"zip": "454000", "streets": ["Ленина", "Кирова", "Цвиллинга", "Революции", "Труда", "Братьев Кашириных", "Свободы", "Советская"]},
            "Omsk": {"zip": "644000", "streets": ["Ленина", "Маркса", "Красный путь", "Лобкова", "Герцена", "Масленникова", "Дмитриева", "Химиков"]},
            "Samara": {"zip": "443000", "streets": ["Ленинградская", "Молодогвардейская", "Куйбышева", "Галактионовская", "Некрасовская", "Вилоновская", "Чкалова", "Победы"]},
            "Rostov-on-Don": {"zip": "344000", "streets": ["Большая Садовая", "Пушкинская", "Ворошиловский проспект", "Буденновский проспект", "Соколова", "Газетный", "Социалистическая", "Серафимовича"]},
            "Ufa": {"zip": "450000", "streets": ["Ленина", "Заки Валиди", "Октябрьской Революции", "Коммунистическая", "Менделеева", "Цюрупы", "Достоевского", "Пушкина"]},
            "Krasnoyarsk": {"zip": "660000", "streets": ["Ленина", "Мира", "Карла Маркса", "Красной Армии", "Дубровинского", "Партизана Железняка", "Кирова", "Взлетная"]},
            "Perm": {"zip": "614000", "streets": ["Ленина", "Комсомольский проспект", "Революции", "Куйбышева", "Сибирская", "Петропавловская", "Газеты Звезда", "Монастырская"]},
            "Voronezh": {"zip": "394000", "streets": ["Революции 1905 года", "Ленина", "Кольцовская", "Плехановская", "Карла Маркса", "Никитинская", "Фридриха Энгельса", "Студенческая"]},
            "Volgograd": {"zip": "400000", "streets": ["Ленина", "Мира", "Советская", "Коммунистическая", "Краснознаменская", "Рокоссовского", "Канунникова", "Рабоче-Крестьянская"]},
            "Krasnodar": {"zip": "350000", "streets": ["Красная", "Северная", "Ставропольская", "Кубанская Набережная", "Седина", "Гимназическая", "Мира", "Карасунская"]},
            "Saratov": {"zip": "410000", "streets": ["Московская", "Волжская", "Радищева", "Чернышевского", "Кирова", "Первомайская", "Мичурина", "Рахова"]},
            "Tyumen": {"zip": "625000", "streets": ["Ленина", "Республики", "Герцена", "Володарского", "Семакова", "Мельникайте", "Орджоникидзе", "Профсоюзная"]},
            "Izhevsk": {"zip": "426000", "streets": ["Ленина", "Горького", "Пушкинская", "Советская", "Красная", "Карла Маркса", "Удмуртская", "Холмогорова"]},
            "Barnaul": {"zip": "656000", "streets": ["Ленина", "Мира", "Красноармейский проспект", "Социалистический проспект", "Павловский тракт", "Папанинцев", "Малахова", "Чкалова"]}
        }
    },
    "CA": {
        "name": "Canada",
        "cities": {
            "Toronto": {"zip": "M5H 2N2", "streets": ["Yonge Street", "Queen Street West", "King Street West", "Bloor Street", "Dundas Street", "College Street", "Spadina Avenue", "Bay Street"]},
            "Montreal": {"zip": "H2Y 1C6", "streets": ["Saint-Catherine Street", "Sherbrooke Street", "René-Lévesque Boulevard", "Saint-Laurent Boulevard", "Crescent Street", "Peel Street", "McGill Street", "Notre-Dame Street"]},
            "Vancouver": {"zip": "V6B 2W9", "streets": ["Robson Street", "Granville Street", "Davie Street", "Broadway", "Commercial Drive", "Main Street", "Hastings Street", "Cambie Street"]},
            "Calgary": {"zip": "T2P 1J9", "streets": ["Stephen Avenue", "17th Avenue SW", "Kensington Road NW", "Crowchild Trail", "Bow Trail", "Memorial Drive", "Centre Street", "Macleod Trail"]},
            "Edmonton": {"zip": "T5J 0K2", "streets": ["Jasper Avenue", "Whyte Avenue", "124 Street", "Calgary Trail", "Stony Plain Road", "Gateway Boulevard", "Groat Road", "91 Street"]},
            "Ottawa": {"zip": "K1P 1J1", "streets": ["Sparks Street", "Rideau Street", "Bank Street", "Elgin Street", "Somerset Street", "Bronson Avenue", "Preston Street", "Laurier Avenue"]},
            "Winnipeg": {"zip": "R3C 3A5", "streets": ["Portage Avenue", "Main Street", "Broadway", "Corydon Avenue", "Henderson Highway", "Regent Avenue", "Notre Dame Avenue", "Ellice Avenue"]},
            "Quebec City": {"zip": "G1R 2J6", "streets": ["Grande Allée", "Rue Saint-Jean", "Boulevard René-Lévesque", "Rue de la Couronne", "Rue Cartier", "Avenue des Érables", "Rue Myrand", "Chemin Sainte-Foy"]},
            "Hamilton": {"zip": "L8P 4R5", "streets": ["James Street North", "King Street West", "Barton Street East", "Main Street East", "Cannon Street East", "York Boulevard", "Concession Street", "Ottawa Street North"]},
            "Kitchener": {"zip": "N2G 4X1", "streets": ["King Street West", "Weber Street North", "Victoria Street North", "Frederick Street", "Charles Street West", "Duke Street West", "Lancaster Street West", "Courtland Avenue East"]},
            "London": {"zip": "N6A 1M3", "streets": ["Dundas Street", "Richmond Street", "Oxford Street", "Adelaide Street", "King Street", "Commissioners Road", "Wonderland Road", "Wharncliffe Road"]},
            "Victoria": {"zip": "V8W 1P6", "streets": ["Government Street", "Douglas Street", "Yates Street", "Fort Street", "View Street", "Johnson Street", "Pandora Avenue", "Hillside Avenue"]},
            "Regina": {"zip": "S4P 3Y2", "streets": ["Victoria Avenue", "Albert Street", "Broad Street", "Saskatchewan Drive", "Dewdney Avenue", "13th Avenue", "Rochdale Boulevard", "Ring Road"]},
            "Saskatoon": {"zip": "S7K 3J7", "streets": ["Broadway Avenue", "8th Street", "22nd Street", "Idylwyld Drive", "Circle Drive", "Preston Avenue", "Warman Road", "College Drive"]},
            "St. John's": {"zip": "A1C 1A9", "streets": ["Water Street", "Duckworth Street", "George Street", "Military Road", "New Gower Street", "Harbour Drive", "Kenmount Road", "Topsail Road"]},
            "Halifax": {"zip": "B3J 1S9", "streets": ["Barrington Street", "Spring Garden Road", "Gottingen Street", "Quinpool Road", "Robie Street", "Coburg Road", "South Street", "Inglis Street"]},
            "Moncton": {"zip": "E1C 8R3", "streets": ["Main Street", "Mountain Road", "Elmwood Drive", "Mapleton Road", "Trinity Drive", "Collishaw Street", "Vaughan Harvey Boulevard", "Wheeler Boulevard"]},
            "Surrey": {"zip": "V3T 4H4", "streets": ["King George Boulevard", "Fraser Highway", "128 Street", "152 Street", "176 Street", "Scott Road", "72 Avenue", "88 Avenue"]},
            "Laval": {"zip": "H7T 2R1", "streets": ["Boulevard des Laurentides", "Boulevard Sainte-Rose", "Boulevard Curé-Labelle", "Autoroute des Laurentides", "Boulevard Saint-Martin", "Boulevard Cartier", "Boulevard Chomedey", "Boulevard Samson"]},
            "Markham": {"zip": "L3R 9W3", "streets": ["Highway 7", "Major Mackenzie Drive", "16th Avenue", "Steeles Avenue", "Woodbine Avenue", "McCowan Road", "Kennedy Road", "Warden Avenue"]}
        }
    },
    "AU": {
        "name": "Australia",
        "cities": {
            "Sydney": {"zip": "2000", "streets": ["George Street", "Pitt Street", "Castlereagh Street", "Elizabeth Street", "Macquarie Street", "Phillip Street", "Bridge Street", "Circular Quay"]},
            "Melbourne": {"zip": "3000", "streets": ["Collins Street", "Bourke Street", "Swanston Street", "Flinders Street", "Elizabeth Street", "Queen Street", "King Street", "Spencer Street"]},
            "Brisbane": {"zip": "4000", "streets": ["Queen Street", "Adelaide Street", "Ann Street", "Edward Street", "Albert Street", "Charlotte Street", "Mary Street", "Creek Street"]},
            "Perth": {"zip": "6000", "streets": ["Hay Street", "Murray Street", "St Georges Terrace", "Wellington Street", "Barrack Street", "William Street", "King Street", "Pier Street"]},
            "Adelaide": {"zip": "5000", "streets": ["Rundle Mall", "King William Street", "North Terrace", "Hindley Street", "Grenfell Street", "Currie Street", "Waymouth Street", "Pirie Street"]},
            "Gold Coast": {"zip": "4217", "streets": ["Surfers Paradise Boulevard", "Cavill Avenue", "Ferny Avenue", "Orchid Avenue", "Beach Road", "The Esplanade", "Broadbeach Boulevard", "Pacific Fair Drive"]},
            "Newcastle": {"zip": "2300", "streets": ["Hunter Street", "King Street", "Scott Street", "Darby Street", "Beaumont Street", "Auckland Street", "Union Street", "Watt Street"]},
            "Canberra": {"zip": "2600", "streets": ["Northbourne Avenue", "London Circuit", "Alinga Street", "Civic Square", "Petrie Street", "Akuna Street", "Bunda Street", "Garema Place"]},
            "Sunshine Coast": {"zip": "4558", "streets": ["Horton Parade", "Ocean Street", "First Avenue", "Sixth Avenue", "Aerodrome Road", "Duporth Avenue", "Alexandra Parade", "Bulcock Street"]},
            "Wollongong": {"zip": "2500", "streets": ["Crown Street", "Keira Street", "Corrimal Street", "Burelli Street", "Church Street", "Market Street", "Flinders Street", "Harbour Street"]},
            "Hobart": {"zip": "7000", "streets": ["Elizabeth Street", "Liverpool Street", "Collins Street", "Macquarie Street", "Harrington Street", "Murray Street", "Bathurst Street", "Campbell Street"]},
            "Geelong": {"zip": "3220", "streets": ["Moorabool Street", "Ryrie Street", "Malop Street", "Yarra Street", "Little Malop Street", "Pakington Street", "High Street", "Gheringhap Street"]},
            "Townsville": {"zip": "4810", "streets": ["Flinders Street", "Sturt Street", "Walker Street", "Stanley Street", "Denham Street", "Ogden Street", "Ross River Road", "Charters Towers Road"]},
            "Cairns": {"zip": "4870", "streets": ["Sheridan Street", "Lake Street", "Abbott Street", "Grafton Street", "Spence Street", "Aplin Street", "Shields Street", "McLeod Street"]},
            "Darwin": {"zip": "0800", "streets": ["Mitchell Street", "Smith Street", "Knuckey Street", "Bennett Street", "Cavenagh Street", "Woods Street", "Edmunds Street", "Harry Chan Avenue"]},
            "Toowoomba": {"zip": "4350", "streets": ["Ruthven Street", "Margaret Street", "Russell Street", "Neil Street", "Hume Street", "Water Street", "James Street", "Herries Street"]},
            "Ballarat": {"zip": "3350", "streets": ["Sturt Street", "Mair Street", "Lydiard Street", "Dana Street", "Doveton Street", "Armstrong Street", "Eureka Street", "Wendouree Parade"]},
            "Bendigo": {"zip": "3550", "streets": ["Pall Mall", "Hargreaves Street", "Mitchell Street", "View Street", "Lyttleton Terrace", "Barnard Street", "High Street", "Charing Cross"]},
            "Albury": {"zip": "2640", "streets": ["Dean Street", "Swift Street", "Kiewa Street", "Olive Street", "Smollett Street", "Townsend Street", "Wilson Street", "Young Street"]},
            "Launceston": {"zip": "7250", "streets": ["Brisbane Street", "Charles Street", "George Street", "Wellington Street", "York Street", "Cameron Street", "Paterson Street", "St John Street"]}
        }
    },
    "JP": {
        "name": "Japan",
        "cities": {
            "Tokyo": {"zip": "100-0001", "streets": ["Ginza", "Shibuya", "Shinjuku", "Asakusa", "Harajuku", "Akihabara", "Ueno", "Ikebukuro"]},
            "Osaka": {"zip": "530-0001", "streets": ["Dotonbori", "Namba", "Umeda", "Shinsekai", "Tennoji", "Sumiyoshi", "Nippombashi", "Kitahama"]},
            "Yokohama": {"zip": "220-0001", "streets": ["Minato Mirai", "Chinatown", "Noge", "Kanazawa-ku", "Kohoku New Town", "Tsurumi", "Kanagawa-ku", "Nishi-ku"]},
            "Nagoya": {"zip": "460-0001", "streets": ["Sakae", "Osu", "Kanayama", "Nagoya Station", "Hisaya-odori", "Marunouchi", "Nishiki", "Fushimi"]},
            "Sapporo": {"zip": "060-0001", "streets": ["Susukino", "Odori", "Maruyama", "Tanuki-koji", "Chitose", "Makomanai", "Toyohira", "Shiroishi"]},
            "Fukuoka": {"zip": "810-0001", "streets": ["Tenjin", "Hakata", "Nakasu", "Momochihama", "Ohori", "Yakuin", "Nishijin", "Higashi-ku"]},
            "Kobe": {"zip": "650-0001", "streets": ["Sannomiya", "Motomachi", "Harborland", "Kitano", "Suma", "Tarumi", "Nada", "Hyogo-ku"]},
            "Kyoto": {"zip": "600-0001", "streets": ["Gion", "Pontocho", "Kawaramachi", "Arashiyama", "Fushimi", "Kiyomizu", "Nijo", "Kinkaku-ji"]},
            "Kawasaki": {"zip": "210-0001", "streets": ["Kawasaki", "Musashi-Kosugi", "Noborito", "Shukugawara", "Takatsu", "Miyamae", "Nakahara", "Saiwai"]},
            "Saitama": {"zip": "330-0001", "streets": ["Omiya", "Urawa", "Kawaguchi", "Koshigaya", "Tokorozawa", "Kawagoe", "Kasukabe", "Ageo"]},
            "Hiroshima": {"zip": "730-0001", "streets": ["Hondori", "Kamiyacho", "Hacchobori", "Naka-ku", "Minami-ku", "Nishi-ku", "Higashi-ku", "Asaminami-ku"]},
            "Sendai": {"zip": "980-0001", "streets": ["Ichibancho", "Kokubuncho", "Chuo", "Aoba-ku", "Miyagino-ku", "Wakabayashi-ku", "Taihaku-ku", "Izumi-ku"]},
            "Kitakyushu": {"zip": "803-0001", "streets": ["Kokura", "Yahata", "Wakamatsu", "Tobata", "Moji", "Kokurakita", "Kokuraminami", "Yahatanishi"]},
            "Chiba": {"zip": "260-0001", "streets": ["Chuo-ku", "Hanamigawa-ku", "Inage-ku", "Wakaba-ku", "Mihama-ku", "Midori-ku", "Makuhari", "Kemigawa"]},
            "Sakai": {"zip": "590-0001", "streets": ["Sakai-ku", "Naka-ku", "Higashi-ku", "Nishi-ku", "Minami-ku", "Kita-ku", "Mihara-ku", "Mozu"]},
            "Niigata": {"zip": "950-0001", "streets": ["Bandaijima", "Furumachi", "Honcho", "Chuo-ku", "Kita-ku", "Higashi-ku", "Konan-ku", "Akiha-ku"]},
            "Hamamatsu": {"zip": "430-0001", "streets": ["Naka-ku", "Higashi-ku", "Nishi-ku", "Minami-ku", "Kita-ku", "Hamakita-ku", "Tenryu-ku", "Zashiki"]},
            "Kumamoto": {"zip": "860-0001", "streets": ["Chuo-ku", "Higashi-ku", "Nishi-ku", "Minami-ku", "Kita-ku", "Toshima", "Suizenji", "Kumamoto-jo"]},
            "Okayama": {"zip": "700-0001", "streets": ["Kita-ku", "Naka-ku", "Higashi-ku", "Minami-ku", "Omoto", "Korakuen", "Nishigawa", "Higashiyama"]},
            "Sagamihara": {"zip": "252-0001", "streets": ["Chuo-ku", "Minami-ku", "Midori-ku", "Hashimoto", "Sagami-Ono", "Fuchinobe", "Sagamihara", "Tsukui"]}
        }
    }
}

# User states for dialog flow
user_states = {}

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Health check endpoint
@app.get("/")
async def root():
    return {"message": "Multi-account bot API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "telegram_bot": "active"}

# Models
class EmailAccount(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    base_email: str
    variants: List[str]
    used_variants: List[str] = []  # Track which variants have been used
    created_at: datetime = Field(default_factory=datetime.utcnow)
    user_id: str

class SimpleFieldConfig(BaseModel):
    field_name: str
    field_type: str  # "username", "password", "phone", "name", "static"
    static_value: Optional[str] = None
    length: Optional[int] = None
    pattern: Optional[str] = None

class AccountTemplate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    fields: List[SimpleFieldConfig]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    user_id: str

class GeneratedAccount(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    username: str
    password: str
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    birth_date: Optional[str] = None
    additional_data: Dict[str, Any] = {}
    template_used: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    used: bool = False
    user_id: str

class EmailSettings(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    provider: str  # outlook, gmail, etc
    encrypted_password: str
    imap_server: str
    imap_port: int
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class SavedAccount(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    username: str
    password: str
    phone: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    birth_date: Optional[str] = None
    additional_data: Dict[str, Any] = {}
    template_used: str
    original_account_id: str
    saved_at: datetime = Field(default_factory=datetime.utcnow)
    user_id: str
    notes: Optional[str] = None
    email_results: Optional[Dict[str, Any]] = None  # Store codes, links, content, timestamp

# Request models
class AddEmailRequest(BaseModel):
    email: str

class CreateSimpleTemplateRequest(BaseModel):
    name: str
    fields: List[SimpleFieldConfig]

class CreateAccountRequest(BaseModel):
    template_id: str
    email_variant: str

class GetCodeRequest(BaseModel):
    email: str  # базовый email (настройки IMAP)
    target_email: Optional[str] = None  # email с точкой для поиска в письмах

class EmailSettingsRequest(BaseModel):
    email: str
    provider: str
    app_password: str

class SaveAccountRequest(BaseModel):
    account_id: str
    notes: Optional[str] = None
    email_results: Optional[Dict[str, Any]] = None  # codes, links, content, timestamp

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    per_page: int
    total_pages: int

# Utility functions
def encrypt_password(password: str) -> str:
    """Encrypt password"""
    return base64.urlsafe_b64encode(cipher_suite.encrypt(password.encode())).decode()

def decrypt_password(encrypted_password: str) -> str:
    """Decrypt password"""
    return cipher_suite.decrypt(base64.urlsafe_b64decode(encrypted_password.encode())).decode()

def generate_email_variants(base_email: str) -> List[str]:
    """Generate all possible variants of Gmail with dots"""
    if '@gmail.com' not in base_email.lower():
        return [base_email]
    
    local_part, domain = base_email.split('@')
    
    # Check if login is too long
    if len(local_part) > 20:
        return [base_email]  # Return original if too long
    
    variants = set()
    
    # Generate all combinations with dots (limit to prevent too many)
    def add_dots(s, pos=0, result="", depth=0):
        if depth > 20:  # Increased limit to 20
            return
        if pos == len(s):
            variants.add(f"{result}@{domain}")
            return
        
        # Add character without dot
        add_dots(s, pos + 1, result + s[pos], depth + 1)
        
        # Add character with dot (if not at the end)
        if pos < len(s) - 1 and len(variants) < 10000:  # Increase limit to 10,000 variants
            add_dots(s, pos + 1, result + s[pos] + ".", depth + 1)
    
    add_dots(local_part)
    return list(variants)

def generate_field_value(field_config: SimpleFieldConfig, base_email: str = "", geographic_context: Dict = None) -> str:
    """Generate field value based on simple configuration"""
    if field_config.field_type == "static":
        return field_config.static_value or ""
    
    elif field_config.field_type == "username":
        # Extended word list for username generation
        username_words = [
            "admin", "user", "player", "gamer", "pro", "master", "king", "queen", "super", "mega",
            "ultra", "power", "fire", "ice", "storm", "thunder", "shadow", "light", "dark", "bright",
            "cool", "hot", "fast", "slow", "big", "small", "red", "blue", "green", "black", "white",
            "gold", "silver", "bronze", "diamond", "star", "moon", "sun", "sky", "ocean", "mountain",
            "forest", "dragon", "wolf", "tiger", "eagle", "lion", "bear", "shark", "snake", "cat",
            "dog", "bird", "fish", "fox", "deer", "horse", "cow", "pig", "sheep", "goat", "duck",
            "chicken", "rabbit", "mouse", "rat", "bat", "spider", "ant", "bee", "fly", "butterfly",
            "flower", "tree", "grass", "leaf", "rock", "stone", "sand", "water", "fire", "air",
            "earth", "metal", "wood", "glass", "plastic", "paper", "cloth", "leather", "rubber", "oil",
            "gas", "steam", "smoke", "dust", "mud", "snow", "ice", "rain", "wind", "storm", "thunder",
            "lightning", "rainbow", "cloud", "mist", "fog", "dew", "frost", "hail", "sleet", "sun",
            "apple", "banana", "orange", "grape", "lemon", "lime", "cherry", "berry", "peach", "pear",
            "plum", "melon", "mango", "kiwi", "pineapple", "coconut", "date", "fig", "olive", "tomato",
            "music", "song", "dance", "art", "paint", "draw", "write", "read", "book", "story",
            "game", "play", "fun", "joy", "happy", "sad", "angry", "calm", "peace", "love",
            "dream", "hope", "wish", "magic", "wizard", "fairy", "angel", "demon", "ghost", "spirit",
            "hero", "villain", "knight", "warrior", "soldier", "ninja", "pirate", "cowboy", "pilot", "driver"
        ]
        
        # Generate different patterns
        patterns = [
            # Word + Numbers
            lambda: f"{random.choice(username_words)}{random.randint(1, 9999)}",
            # Word + Word + Numbers
            lambda: f"{random.choice(username_words)}{random.choice(username_words)}{random.randint(1, 999)}",
            # Word + Underscore + Numbers
            lambda: f"{random.choice(username_words)}_{random.randint(1, 9999)}",
            # Word + Word + Underscore + Numbers
            lambda: f"{random.choice(username_words)}_{random.choice(username_words)}{random.randint(1, 999)}",
            # Numbers + Word
            lambda: f"{random.randint(1, 999)}{random.choice(username_words)}",
            # Word + Letter + Numbers
            lambda: f"{random.choice(username_words)}{random.choice(string.ascii_lowercase)}{random.randint(1, 999)}",
        ]
        
        return random.choice(patterns)()
    
    elif field_config.field_type == "password":
        length = field_config.length or 8
        chars = string.ascii_letters + string.digits + "!@#$%"
        return ''.join(random.choices(chars, k=length))
    
    elif field_config.field_type == "phone":
        pattern = field_config.pattern or "08xxxxxxxx"
        result = ""
        for char in pattern:
            if char.lower() == 'x':
                result += random.choice(string.digits)
            else:
                result += char
        return result
    
    elif field_config.field_type == "name":
        names = ["Alex", "John", "Maria", "Anna", "David", "Sarah", "Michael", "Lisa", "Tom", "Kate"]
        return random.choice(names)
    
    elif field_config.field_type == "email":
        return base_email
    
    elif field_config.field_type == "address":
        # Generate full address using geographic context for consistency
        if geographic_context:
            country_data = COUNTRIES_DATA[geographic_context["country_code"]]
            city_name = geographic_context["city_name"]
            city_data = geographic_context["city_data"]
        else:
            # Fallback to random if no context provided
            country_code = field_config.pattern if field_config.pattern and field_config.pattern in COUNTRIES_DATA else random.choice(list(COUNTRIES_DATA.keys()))
            country_data = COUNTRIES_DATA[country_code]
            city_name = random.choice(list(country_data["cities"].keys()))
            city_data = country_data["cities"][city_name]
        
        street = random.choice(city_data["streets"])
        house_number = random.randint(1, 9999)
        
        # Add apartment/unit occasionally
        apartment = ""
        if random.random() < 0.3:  # 30% chance of apartment
            apartment = f", Apt {random.randint(1, 50)}"
        
        # Transliterate address to Latin
        address = f"{house_number} {street}{apartment}, {city_name}, {country_data['name']}, {city_data['zip']}"
        return transliterate_cyrillic(address)
    
    elif field_config.field_type == "country":
        if geographic_context:
            return transliterate_cyrillic(geographic_context["country_name"])
        else:
            # Fallback to random if no context provided
            country_code = field_config.pattern if field_config.pattern and field_config.pattern in COUNTRIES_DATA else random.choice(list(COUNTRIES_DATA.keys()))
            return transliterate_cyrillic(COUNTRIES_DATA[country_code]["name"])
    
    elif field_config.field_type == "city":
        if geographic_context:
            return transliterate_cyrillic(geographic_context["city_name"])
        else:
            # Fallback to random if no context provided
            country_code = field_config.pattern if field_config.pattern and field_config.pattern in COUNTRIES_DATA else random.choice(list(COUNTRIES_DATA.keys()))
            city_name = random.choice(list(COUNTRIES_DATA[country_code]["cities"].keys()))
            return transliterate_cyrillic(city_name)
    
    elif field_config.field_type == "zip":
        if geographic_context:
            return geographic_context["city_data"]["zip"]
        else:
            # Fallback to random if no context provided
            country_code = field_config.pattern if field_config.pattern and field_config.pattern in COUNTRIES_DATA else random.choice(list(COUNTRIES_DATA.keys()))
            city_name = random.choice(list(COUNTRIES_DATA[country_code]["cities"].keys()))
            return COUNTRIES_DATA[country_code]["cities"][city_name]["zip"]
    
    return ""

def generate_account_data(template: AccountTemplate, email: str) -> Dict[str, Any]:
    """Generate account data based on template with synchronized geographical fields"""
    data = {"email": email}
    
    # First pass: determine country for geographical consistency
    geographic_context = {}
    has_geographic_fields = any(
        field.field_type in ["address", "country", "city", "zip"] 
        for field in template.fields
    )
    
    if has_geographic_fields:
        # Find if any field specifies a country pattern
        specified_country = None
        for field_config in template.fields:
            if field_config.field_type in ["address", "country", "city", "zip"] and field_config.pattern:
                if field_config.pattern in COUNTRIES_DATA:
                    specified_country = field_config.pattern
                    break
        
        # Use specified country or pick random one
        country_code = specified_country or random.choice(list(COUNTRIES_DATA.keys()))
        country_data = COUNTRIES_DATA[country_code]
        city_name = random.choice(list(country_data["cities"].keys()))
        city_data = country_data["cities"][city_name]
        
        geographic_context = {
            "country_code": country_code,
            "country_name": country_data["name"],
            "city_name": city_name,
            "city_data": city_data
        }
    
    # Second pass: generate field values with context
    for field_config in template.fields:
        value = generate_field_value(field_config, email, geographic_context)
        
        # Map to standard fields
        if field_config.field_name == "username":
            data["username"] = value
        elif field_config.field_name == "password":
            data["password"] = value
        elif field_config.field_name == "phone":
            data["phone"] = value
        elif field_config.field_name == "first_name":
            data["first_name"] = value
        elif field_config.field_name == "last_name":
            data["last_name"] = value
        elif field_config.field_name == "birth_date":
            data["birth_date"] = value
        else:
            data[field_config.field_name] = value
    
    return data

async def get_email_codes_imap(email_settings: EmailSettings, target_email: str = None) -> Dict[str, List[str]]:
    """Get verification codes and links from email using IMAP for specific target email"""
    try:
        # Decrypt password
        try:
            password = decrypt_password(email_settings.encrypted_password)
        except Exception as e:
            logger.error(f"Failed to decrypt password: {e}")
            return {"codes": [], "links": [], "email_content": f"Ошибка расшифровки пароля: {str(e)}"}
        
        # Determine correct IMAP settings based on email domain
        if "@gmail.com" in email_settings.email.lower():
            imap_server = "imap.gmail.com"
            imap_port = 993
        elif "@outlook.com" in email_settings.email.lower() or "@hotmail.com" in email_settings.email.lower():
            imap_server = "outlook.office365.com"
            imap_port = 993
        else:
            # Use settings from database
            imap_server = email_settings.imap_server
            imap_port = email_settings.imap_port
            
        logger.info(f"Connecting to IMAP: {imap_server}:{imap_port} with email: {email_settings.email}")
        
        # Connect to IMAP server
        try:
            imap = imaplib.IMAP4_SSL(imap_server, imap_port)
            login_result = imap.login(email_settings.email, password)
            logger.info(f"IMAP login successful: {login_result}")
        except Exception as e:
            logger.error(f"IMAP connection/login failed: {e}")
            return {"codes": [], "links": [], "email_content": f"Ошибка подключения к почте: {str(e)}. Проверьте настройки и пароль приложения."}
        
        # Select INBOX
        try:
            imap.select('INBOX')
        except Exception as e:
            logger.error(f"Failed to select INBOX: {e}")
            imap.logout()
            return {"codes": [], "links": [], "email_content": f"Ошибка доступа к папке INBOX: {str(e)}"}
        
        # Search for very recent emails (last 5 minutes only - NEW emails)
        import datetime
        current_time = datetime.datetime.now()
        since_time = current_time - datetime.timedelta(minutes=30)  # Увеличил до 30 минут
        since_date = since_time.strftime('%d-%b-%Y')
        
        # Search for recent emails only
        try:
            # Get all recent emails first 
            _, message_ids = imap.search(None, 'ALL')
            if message_ids[0]:
                # Get last 10 emails instead of just UNSEEN
                recent_messages = message_ids[0].split()[-10:]
            else:
                recent_messages = []
                
        except Exception as e:
            logger.error(f"Email search failed: {e}")
            imap.logout()
            return {"codes": [], "links": [], "email_content": f"Ошибка поиска писем: {str(e)}"}
        
        if not recent_messages:
            logger.info("No emails found")
            imap.logout()
            return {"codes": [], "links": [], "email_content": "Письма не найдены"}
        
        codes = []
        links = []
        email_content = ""
        found_target_email = False
        
        # Process only the most recent emails (last 10)
        logger.info(f"Searching in {len(recent_messages)} recent emails for target: {target_email}")
        
        for msg_id in recent_messages:
            try:
                _, msg_data = imap.fetch(msg_id, '(RFC822)')
                msg = email.message_from_bytes(msg_data[0][1])
                
                # Get email subject and from
                subject = msg.get('Subject', 'No Subject')
                from_addr = msg.get('From', 'Unknown')
                to_addr = msg.get('To', '')
                date_header = msg.get('Date', '')
                
                logger.info(f"Processing email: '{subject}' from {from_addr}")
                
                # Get email body (both plain text and HTML)
                body = ""
                html_body = ""
                
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            try:
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            except:
                                body = str(part.get_payload())
                        elif part.get_content_type() == "text/html":
                            try:
                                html_body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            except:
                                html_body = str(part.get_payload())
                else:
                    try:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except:
                        body = str(msg.get_payload())
                
                # Combine all text for search
                full_content = f"{subject} {from_addr} {to_addr} {body} {html_body}"
                
                # Check if this email mentions the target email address or if no target specified
                if not target_email or target_email.lower() in full_content.lower():
                    found_target_email = True
                    logger.info(f"Found relevant email: {subject}")
                    
                    # Store email content for display (first 500 chars)
                    email_content = f"📧 **{subject}**\n📤 **От:** {from_addr}\n📅 **Дата:** {date_header}\n\n**Содержимое:**\n{body[:500]}..."
                    
                    # Extract verification codes (более строгие паттерны)
                    code_patterns = [
                        r'\b\d{4,8}\b',  # Только цифры 4-8 символов
                        r'\b[A-Z0-9]{6,12}\b',  # Буквы и цифры 6-12 символов  
                        r'(?:code|token|pin|otp|verification|confirm)[:\s=]+([A-Z0-9]{4,12})',  # "code: XXXX"
                    ]
                    
                    # Extract confirmation links (улучшенные паттерны)
                    link_patterns = [
                        r'href="(https?://[^"]+(?:confirm|verify|activate|validation|registration|signup)[^"]*)"',  # href links
                        r'(https?://[^\s<>"\']+(?:confirm|verify|activate|validation|registration|signup)[^\s<>"\']*)',  # direct links
                        r'href="(https?://[^"]{30,})"',  # Any long href link (likely activation)
                        r'(https?://[^\s<>"\']{40,})',  # Any long direct link
                    ]
                    
                    # Find codes in this email
                    for pattern in code_patterns:
                        matches = re.findall(pattern, full_content, re.IGNORECASE)
                        for match in matches:
                            if isinstance(match, tuple):
                                codes.extend([m for m in match if m])
                            else:
                                # Очень строгая фильтрация
                                if (len(match) >= 4 and 
                                    not any(word in match.lower() for word in 
                                           ['html', 'body', 'text', 'email', 'gmail', 'mail', 'http', 'href', 
                                            'style', 'width', 'height', 'your', 'this', 'follow', 'confirm', 
                                            'signup', 'user', 'link', 'emergent']) and
                                    (match.isdigit() or (match.isalnum() and any(c.isdigit() for c in match)))):
                                    codes.append(match)
                    
                    # Find links in this email
                    for pattern in link_patterns:
                        matches = re.findall(pattern, full_content, re.IGNORECASE)
                        links.extend(matches)
                    
                    # If we found the target email, we can stop searching (most recent relevant email)
                    break
                    
            except Exception as e:
                logger.error(f"Error processing email {msg_id}: {e}")
                continue
        
        try:
            imap.logout()
        except:
            pass
        
        if not found_target_email and target_email:
            logger.info(f"No emails found mentioning {target_email}")
            return {"codes": [], "links": [], "email_content": f"Письма с упоминанием {target_email} не найдены среди новых писем"}
        
        # Remove duplicates
        unique_codes = list(set([code for code in codes if len(code) >= 4]))
        unique_links = list(set(links))
        
        logger.info(f"Found for {target_email}: {len(unique_codes)} codes, {len(unique_links)} links")
        
        return {
            "codes": unique_codes,
            "links": unique_links,
            "email_content": email_content or "Письмо найдено, но коды/ссылки не обнаружены"
        }
        
    except Exception as e:
        logger.error(f"Error getting codes from email: {e}")
        return {"codes": [], "links": [], "email_content": f"Ошибка при поиске писем: {str(e)}"}

# Telegram Bot Functions
async def send_telegram_message(chat_id: str, text: str, reply_markup=None):
    """Send message to Telegram"""
    async with httpx.AsyncClient() as client:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        
        response = await client.post(f"{TELEGRAM_API_URL}/sendMessage", json=payload)
        return response.json()

async def send_document(chat_id: str, document_data: bytes, filename: str, caption: str = ""):
    """Send document to Telegram"""
    async with httpx.AsyncClient() as client:
        files = {
            'document': (filename, document_data, 'application/octet-stream')
        }
        data = {
            'chat_id': chat_id,
            'caption': caption
        }
        
        response = await client.post(f"{TELEGRAM_API_URL}/sendDocument", files=files, data=data)
        return response.json()

async def create_main_keyboard():
    """Create main menu inline keyboard"""
    return {
        "inline_keyboard": [
            [{"text": "➕ Добавить почту", "callback_data": "add_email"}],
            [{"text": "📧 Просмотр почты", "callback_data": "view_emails"}],
            [{"text": "⚙️ Создать шаблон", "callback_data": "setup_template"}],
            [{"text": "📋 Просмотр шаблонов", "callback_data": "view_templates"}],
            [{"text": "🧪 Сгенерировать аккаунт", "callback_data": "generate_account"}],
            [{"text": "👤 Просмотр аккаунтов", "callback_data": "view_history"}],
            [{"text": "🔑 Получить коды", "callback_data": "get_codes"}],
            [{"text": "📤 Экспорт данных", "callback_data": "export_data"}],
            [{"text": "🔧 Настройки", "callback_data": "settings"}]
        ]
    }

async def create_email_for_codes_keyboard():
    """Create keyboard for selecting email to get codes"""
    # Get email accounts that have IMAP settings configured
    emails_with_settings = []
    async for email_setting in db.email_settings.find({"user_id": "web_user"}):  # Use web_user for data synchronization
        emails_with_settings.append(email_setting['email'])
    
    if not emails_with_settings:
        return {
            "inline_keyboard": [
                [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
            ]
        }
    
    keyboard = {"inline_keyboard": []}
    
    # Add buttons for emails with configured IMAP settings
    for email in emails_with_settings:
        keyboard["inline_keyboard"].append([{
            "text": f"📧 {email}",
            "callback_data": f"get_codes_{email}"
        }])
    
    keyboard["inline_keyboard"].append([{"text": "🔙 Главное меню", "callback_data": "main_menu"}])
    
    return keyboard

async def create_email_variants_for_codes_keyboard(base_email: str):
    """Create keyboard for selecting email variant to search codes for"""
    # Get email variants for this base email
    email_data = await db.emails.find_one({"base_email": base_email, "user_id": "web_user"})  # Use web_user for data synchronization
    
    keyboard = {"inline_keyboard": []}
    
    if email_data and email_data.get('variants'):
        # Show first 10 variants
        variants = email_data['variants'][:10]
        for variant in variants:
            keyboard["inline_keyboard"].append([{
                "text": f"📧 {variant}",
                "callback_data": f"search_codes_{base_email}_{variant}"
            }])
        
        if len(email_data['variants']) > 10:
            keyboard["inline_keyboard"].append([{
                "text": f"📄 Показать еще {len(email_data['variants']) - 10} вариантов",
                "callback_data": f"show_more_variants_{base_email}"
            }])
    else:
        # No variants found, use base email
        keyboard["inline_keyboard"].append([{
            "text": f"📧 {base_email}",
            "callback_data": f"search_codes_{base_email}_{base_email}"
        }])
    
    keyboard["inline_keyboard"].append([{"text": "🔙 Выбор почты", "callback_data": "get_codes"}])
    keyboard["inline_keyboard"].append([{"text": "🔙 Главное меню", "callback_data": "main_menu"}])
    
    return keyboard

async def create_template_keyboard(page: int = 0):
    """Create template selection keyboard with pagination"""
    templates = await db.templates.find({"user_id": "web_user"}).skip(page * 30).limit(30).to_list(30)  # Use web_user for data synchronization
    keyboard = []
    
    for template in templates:
        keyboard.append([{"text": template['name'], "callback_data": f"use_template_{template['id']}"}])
    
    # Add pagination if needed
    nav_buttons = []
    if page > 0:
        nav_buttons.append({"text": "⬅️ Назад", "callback_data": f"templates_page_{page-1}"})
    
    total_templates = await db.templates.count_documents({"user_id": "web_user"})  # Use web_user for data synchronization
    if (page + 1) * 30 < total_templates:
        nav_buttons.append({"text": "➡️ Далее", "callback_data": f"templates_page_{page+1}"})
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([{"text": "🔙 Главное меню", "callback_data": "main_menu"}])
    return {"inline_keyboard": keyboard}

async def create_email_keyboard(page: int = 0):
    """Create email selection keyboard with pagination"""
    emails = await db.emails.find({"user_id": "web_user"}).skip(page * 10).limit(10).to_list(10)  # Use web_user for data synchronization
    keyboard = []
    
    for email_data in emails:
        # Show first few variants from each email
        for i, variant in enumerate(email_data['variants'][:3]):
            short_variant = variant[:25] + "..." if len(variant) > 25 else variant
            keyboard.append([{"text": short_variant, "callback_data": f"select_email_{variant}"}])
    
    # Add pagination
    nav_buttons = []
    if page > 0:
        nav_buttons.append({"text": "⬅️ Назад", "callback_data": f"emails_page_{page-1}"})
    
    total_emails = await db.emails.count_documents({"user_id": "web_user"})  # Use web_user for data synchronization
    if (page + 1) * 10 < total_emails:
        nav_buttons.append({"text": "➡️ Далее", "callback_data": f"emails_page_{page+1}"})
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([{"text": "🔙 Главное меню", "callback_data": "main_menu"}])
    return {"inline_keyboard": keyboard}

async def create_field_type_keyboard():
    """Create field type selection keyboard"""
    return {
        "inline_keyboard": [
            [{"text": "👤 Username", "callback_data": "field_username"}],
            [{"text": "🔐 Password", "callback_data": "field_password"}],
            [{"text": "📱 Phone", "callback_data": "field_phone"}],
            [{"text": "👨 First Name", "callback_data": "field_name"}],
            [{"text": "🏠 Address", "callback_data": "field_address"}],
            [{"text": "🌍 Country", "callback_data": "field_country"}],
            [{"text": "🏙️ City", "callback_data": "field_city"}],
            [{"text": "📮 ZIP Code", "callback_data": "field_zip"}],
            [{"text": "📝 Static Text", "callback_data": "field_static"}],
            [{"text": "✅ Завершить шаблон", "callback_data": "template_done"}],
            [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
        ]
    }

async def format_account_list(accounts: List[dict], start_idx: int = 0, limit: int = 10) -> str:
    """Format account list for display"""
    if not accounts:
        return "📝 Нет созданных аккаунтов"
    
    text = f"📋 <b>Аккаунты (показано {min(limit, len(accounts))} из {len(accounts)})</b>\n\n"
    
    for i, account in enumerate(accounts[start_idx:start_idx + limit], start_idx + 1):
        status = "✅ Доступен" if not account.get('used', False) else "❌ Использован"
        text += f"<b>{i}.</b> {account.get('email', 'N/A')}\n"
        text += f"   👤 <code>{account.get('username', 'N/A')}</code>\n"
        text += f"   🔐 <code>{account.get('password', 'N/A')}</code>\n"
        if account.get('phone'):
            text += f"   📱 {account['phone']}\n"
        text += f"   📅 {account.get('created_at', '')[:10]}\n"
        text += f"   {status}\n\n"
    
    return text

# API Routes
@api_router.post("/telegram/webhook")
async def telegram_webhook(update: dict):
    """Handle Telegram webhook"""
    try:
        if 'message' in update:
            message = update['message']
            chat_id = str(message['chat']['id'])
            text = message.get('text', '')
            
            # Check if user is authorized
            if chat_id != TELEGRAM_USER_ID:
                await send_telegram_message(chat_id, "❌ У вас нет доступа к этому боту")
                return {"status": "unauthorized"}
            
            if text.startswith('/start'):
                keyboard = await create_main_keyboard()
                await send_telegram_message(
                    chat_id, 
                    "🤖 <b>Бот для мультиаккаунтов</b>\n\n"
                    "✅ Генерация email вариантов с точками\n"
                    "✅ Создание аккаунтов по простым шаблонам\n"
                    "✅ Получение кодов из писем\n"
                    "✅ Экспорт данных\n\n"
                    "Выберите действие:",
                    keyboard
                )
                user_states[chat_id] = {"state": "main_menu"}
            
            # Handle text input based on user state
            elif chat_id in user_states:
                state = user_states[chat_id].get("state")
                
                if state == "waiting_email":
                    if "@" in text:
                        variants = generate_email_variants(text)
                        email_account = EmailAccount(
                            base_email=text,
                            variants=variants,
                            user_id="web_user"  # Use web_user for data synchronization
                        )
                        await db.emails.insert_one(email_account.dict())
                        
                        await send_telegram_message(
                            chat_id,
                            f"✅ <b>Email добавлен!</b>\n\n"
                            f"📧 Базовый: {text}\n"
                            f"🔢 Сгенерировано вариантов: {len(variants)}\n\n"
                            f"Примеры:\n" + "\n".join(variants[:5]) +
                            (f"\n... и еще {len(variants)-5}" if len(variants) > 5 else "")
                        )
                        
                        keyboard = await create_main_keyboard()
                        await send_telegram_message(chat_id, "Выберите следующее действие:", keyboard)
                        user_states[chat_id] = {"state": "main_menu"}
                    else:
                        await send_telegram_message(chat_id, "❌ Неверный формат email. Попробуйте еще раз:")
                
                elif state == "waiting_template_name":
                    user_states[chat_id] = {"state": "creating_template", "template_name": text, "fields": []}
                    await send_telegram_message(
                        chat_id,
                        f"📝 <b>Создание шаблона: {text}</b>\n\n"
                        "Добавляйте поля по одному.\n"
                        "Выберите тип поля:",
                        await create_field_type_keyboard()
                    )
                
                elif state == "waiting_static_value":
                    field_data = user_states[chat_id]["current_field"]
                    field_data["static_value"] = text
                    
                    field_config = SimpleFieldConfig(**field_data)
                    user_states[chat_id]["fields"].append(field_config)
                    
                    await send_telegram_message(
                        chat_id,
                        f"✅ Поле добавлено: {field_data['field_name']} = '{text}'\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                    user_states[chat_id]["state"] = "creating_template"
                
                elif state == "waiting_phone_pattern":
                    field_data = user_states[chat_id]["current_field"]
                    field_data["pattern"] = text
                    
                    field_config = SimpleFieldConfig(**field_data)
                    user_states[chat_id]["fields"].append(field_config)
                    
                    await send_telegram_message(
                        chat_id,
                        f"✅ Поле добавлено: Phone с паттерном '{text}'\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                    user_states[chat_id]["state"] = "creating_template"
                
                elif state == "waiting_password_length":
                    try:
                        length = int(text)
                        field_data = user_states[chat_id]["current_field"]
                        field_data["length"] = length
                        
                        field_config = SimpleFieldConfig(**field_data)
                        user_states[chat_id]["fields"].append(field_config)
                        
                        await send_telegram_message(
                            chat_id,
                            f"✅ Поле добавлено: Password длиной {length} символов\n\n"
                            "Добавить еще поле или завершить?",
                            await create_field_type_keyboard()
                        )
                        user_states[chat_id]["state"] = "creating_template"
                    except ValueError:
                        await send_telegram_message(chat_id, "❌ Введите число (например: 8, 12, 16):")
        
        elif 'callback_query' in update:
            callback = update['callback_query']
            chat_id = str(callback['message']['chat']['id'])
            data = callback['data']
            
            if chat_id != TELEGRAM_USER_ID:
                return {"status": "unauthorized"}
            
            # Handle callback data
            if data == "add_email":
                await send_telegram_message(chat_id, "📧 Введите ваш email адрес (лучше Gmail для генерации вариантов):")
                user_states[chat_id] = {"state": "waiting_email"}
            
            elif data == "generate_account":
                templates = await db.templates.find({"user_id": "web_user"}).to_list(1)  # Use web_user for data synchronization
                if not templates:
                    await send_telegram_message(
                        chat_id, 
                        "❌ Сначала создайте шаблон аккаунта!\n"
                        "Используйте кнопку '⚙️ Создать шаблон'"
                    )
                else:
                    keyboard = await create_template_keyboard()
                    await send_telegram_message(chat_id, "🎯 Выберите шаблон для генерации:", keyboard)
            
            elif data.startswith("use_template_"):
                template_id = data.replace("use_template_", "")
                user_states[chat_id] = {"state": "template_selected", "template_id": template_id}
                
                keyboard = await create_email_keyboard()
                await send_telegram_message(chat_id, "📧 Выберите email вариант:", keyboard)
            
            elif data.startswith("select_email_"):
                email = data.replace("select_email_", "")
                
                if chat_id in user_states and user_states[chat_id].get("state") == "template_selected":
                    template_id = user_states[chat_id]["template_id"]
                    
                    # Generate account
                    template = await db.templates.find_one({"id": template_id})
                    if template:
                        template_obj = AccountTemplate(**template)
                        account_data = generate_account_data(template_obj, email)
                        
                        generated_account = GeneratedAccount(
                            email=email,
                            username=account_data.get('username', ''),
                            password=account_data.get('password', ''),
                            phone=account_data.get('phone'),
                            first_name=account_data.get('first_name'),
                            last_name=account_data.get('last_name'),
                            birth_date=account_data.get('birth_date'),
                            additional_data=account_data,
                            template_used=template_obj.name,
                            user_id="web_user"  # Use web_user for data synchronization
                        )
                        
                        await db.accounts.insert_one(generated_account.dict())
                        
                        # Format account info
                        account_text = f"🎉 <b>Аккаунт создан!</b>\n\n"
                        account_text += f"📧 Email: <code>{generated_account.email}</code>\n"
                        account_text += f"👤 Username: <code>{generated_account.username}</code>\n"
                        account_text += f"🔐 Password: <code>{generated_account.password}</code>\n"
                        
                        if generated_account.phone:
                            account_text += f"📱 Phone: <code>{generated_account.phone}</code>\n"
                        if generated_account.first_name:
                            account_text += f"👨 First Name: <code>{generated_account.first_name}</code>\n"
                        if generated_account.last_name:
                            account_text += f"👨 Last Name: <code>{generated_account.last_name}</code>\n"
                        if generated_account.birth_date:
                            account_text += f"📅 Birth Date: <code>{generated_account.birth_date}</code>\n"
                        
                        account_text += f"\n🎯 Шаблон: {generated_account.template_used}"
                        
                        await send_telegram_message(chat_id, account_text)
            
            elif data == "setup_template":
                await send_telegram_message(
                    chat_id, 
                    "📝 <b>Создание простого шаблона</b>\n\n"
                    "Введите название шаблона (например: 'Соцсети', 'Форумы'):"
                )
                user_states[chat_id] = {"state": "waiting_template_name"}
            
            elif data.startswith("field_"):
                field_type = data.replace("field_", "")
                
                if field_type == "username":
                    field_config = SimpleFieldConfig(field_name="username", field_type="username")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: Username (автогенерация)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                
                elif field_type == "password":
                    user_states[chat_id]["current_field"] = {"field_name": "password", "field_type": "password"}
                    user_states[chat_id]["state"] = "waiting_password_length"
                    await send_telegram_message(chat_id, "🔐 Введите длину пароля (например: 8, 12, 16):")
                
                elif field_type == "phone":
                    user_states[chat_id]["current_field"] = {"field_name": "phone", "field_type": "phone"}
                    user_states[chat_id]["state"] = "waiting_phone_pattern"
                    await send_telegram_message(
                        chat_id, 
                        "📱 Введите паттерн телефона (x = случайная цифра)\n\n"
                        "Примеры:\n"
                        "• 08xxxxxxxx (украинский)\n"
                        "• +380xxxxxxxxx (с кодом)\n"
                        "• 7xxxxxxxxxx (российский)"
                    )
                
                elif field_type == "name":
                    field_config = SimpleFieldConfig(field_name="first_name", field_type="name")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: First Name (случайное имя)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                
                elif field_type == "static":
                    user_states[chat_id]["current_field"] = {"field_name": "last_name", "field_type": "static"}
                    user_states[chat_id]["state"] = "waiting_static_value"
                    await send_telegram_message(chat_id, "📝 Введите фиксированное значение (например: фамилию):")
                
                elif field_type == "address":
                    field_config = SimpleFieldConfig(field_name="address", field_type="address")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: Address (случайный адрес)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                
                elif field_type == "country":
                    field_config = SimpleFieldConfig(field_name="country", field_type="country")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: Country (случайная страна)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                
                elif field_type == "city":
                    field_config = SimpleFieldConfig(field_name="city", field_type="city")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: City (случайный город)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
                
                elif field_type == "zip":
                    field_config = SimpleFieldConfig(field_name="zip", field_type="zip")
                    user_states[chat_id]["fields"].append(field_config)
                    await send_telegram_message(
                        chat_id,
                        "✅ Поле добавлено: ZIP Code (случайный индекс)\n\n"
                        "Добавить еще поле или завершить?",
                        await create_field_type_keyboard()
                    )
            
            elif data == "template_done":
                if chat_id in user_states and user_states[chat_id].get("fields"):
                    template = AccountTemplate(
                        name=user_states[chat_id]["template_name"],
                        fields=user_states[chat_id]["fields"],
                        user_id="web_user"  # Use web_user for data synchronization
                    )
                    await db.templates.insert_one(template.dict())
                    
                    fields_info = "\n".join([f"• {f.field_name} ({f.field_type})" for f in template.fields])
                    await send_telegram_message(
                        chat_id,
                        f"✅ <b>Шаблон создан!</b>\n\n"
                        f"📝 Название: {template.name}\n"
                        f"🔧 Поля:\n{fields_info}"
                    )
                    
                    keyboard = await create_main_keyboard()
                    await send_telegram_message(chat_id, "Выберите следующее действие:", keyboard)
                    user_states[chat_id] = {"state": "main_menu"}
                else:
                    await send_telegram_message(chat_id, "❌ Добавьте хотя бы одно поле в шаблон!")
            
            elif data == "export_data":
                accounts = await db.accounts.find({"user_id": "web_user"}).to_list(1000)  # Use web_user for data synchronization
                if not accounts:
                    await send_telegram_message(chat_id, "📭 Нет данных для экспорта")
                else:
                    output = StringIO()
                    writer = csv.writer(output)
                    
                    writer.writerow(['Email', 'Username', 'Password', 'Phone', 'First_Name', 'Last_Name', 'Birth_Date', 'Template', 'Created', 'Used'])
                    
                    for account in accounts:
                        writer.writerow([
                            account.get('email', ''),
                            account.get('username', ''),
                            account.get('password', ''),
                            account.get('phone', ''),
                            account.get('first_name', ''),
                            account.get('last_name', ''),
                            account.get('birth_date', ''),
                            account.get('template_used', ''),
                            str(account.get('created_at', ''))[:19],
                            'Да' if account.get('used', False) else 'Нет'
                        ])
                    
                    csv_data = output.getvalue().encode('utf-8')
                    
                    await send_document(
                        chat_id, 
                        csv_data, 
                        f"accounts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        f"📤 Экспорт аккаунтов ({len(accounts)} записей)"
                    )
            
            elif data == "view_history":
                accounts = await db.accounts.find({"user_id": "web_user"}).sort("created_at", -1).to_list(30)  # Use web_user for data synchronization
                text = await format_account_list(accounts, 0, 10)
                
                # Add navigation buttons for more accounts
                keyboard = {"inline_keyboard": []}
                if len(accounts) >= 10:
                    keyboard["inline_keyboard"].append([
                        {"text": "📄 Показать еще", "callback_data": "view_accounts_page_1"}
                    ])
                keyboard["inline_keyboard"].append([
                    {"text": "🔙 Главное меню", "callback_data": "main_menu"}
                ])
                
                await send_telegram_message(chat_id, text, keyboard)
            
            elif data == "view_emails":
                emails = await db.emails.find({"user_id": "web_user"}).sort("created_at", -1).to_list(10)  # Use web_user for data synchronization
                if not emails:
                    await send_telegram_message(chat_id, "📭 У вас нет добавленных email адресов")
                else:
                    text = f"📧 <b>Email адреса ({len(emails)} из всех)</b>\n\n"
                    for i, email_data in enumerate(emails, 1):
                        total_variants = len(email_data.get('variants', []))
                        used_variants = len(email_data.get('used_variants', []))
                        available = total_variants - used_variants
                        
                        text += f"<b>{i}.</b> {email_data.get('base_email', 'N/A')}\n"
                        text += f"   📊 Всего: {total_variants} | Использовано: {used_variants} | Доступно: {available}\n"
                        text += f"   📅 {email_data.get('created_at', '')[:10]}\n\n"
                
                keyboard = {"inline_keyboard": [
                    [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
                ]}
                await send_telegram_message(chat_id, text, keyboard)
            
            elif data == "view_templates":
                templates = await db.templates.find({"user_id": "web_user"}).sort("created_at", -1).to_list(10)  # Use web_user for data synchronization
                if not templates:
                    await send_telegram_message(chat_id, "📋 У вас нет созданных шаблонов")
                else:
                    text = f"📋 <b>Шаблоны аккаунтов ({len(templates)} из всех)</b>\n\n"
                    for i, template in enumerate(templates, 1):
                        fields_count = len(template.get('fields', []))
                        text += f"<b>{i}.</b> {template.get('name', 'Без названия')}\n"
                        text += f"   🔧 Полей: {fields_count}\n"
                        text += f"   📅 {template.get('created_at', '')[:10]}\n\n"
                
                keyboard = {"inline_keyboard": [
                    [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
                ]}
                await send_telegram_message(chat_id, text, keyboard)
            
            elif data == "settings":
                settings_text = (
                    "🔧 <b>Настройки</b>\n\n"
                    "⚙️ Доступные настройки:\n"
                    "• IMAP подключения для получения кодов\n"
                    "• Управление шаблонами и полями\n"
                    "• Экспорт данных в различных форматах\n\n"
                    "💡 <b>Инструкция по настройке IMAP:</b>\n"
                    "1. <b>Gmail:</b> Включите 2FA и создайте пароль приложения в настройках Google\n"
                    "2. <b>Outlook:</b> Включите 2FA и создайте пароль приложения в Microsoft Account\n\n"
                    "📚 Для подробной настройки используйте веб-интерфейс"
                )
                
                keyboard = {"inline_keyboard": [
                    [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
                ]}
                await send_telegram_message(chat_id, settings_text, keyboard)
            
            elif data == "get_codes":
                # Show emails with IMAP settings configured
                keyboard = await create_email_for_codes_keyboard()
                if keyboard["inline_keyboard"][0][0]["text"] == "🔙 Главное меню":
                    await send_telegram_message(
                        chat_id, 
                        "❌ <b>Нет настроенных email</b>\n\n"
                        "Для получения кодов сначала добавьте IMAP настройки в веб-интерфейсе:\n"
                        "1. Перейдите в раздел 'Настройки'\n"
                        "2. Добавьте ваш email и пароль приложения\n"
                        "3. Поддерживаются Gmail и Outlook/Hotmail",
                        keyboard
                    )
                else:
                    await send_telegram_message(
                        chat_id,
                        "🔑 <b>Получение кодов</b>\n\n"
                        "Выберите email для поиска кодов подтверждения:\n\n"
                        "ℹ️ Коды ищутся в письмах, полученных за последние 30 минут",
                        keyboard
                    )
            
            elif data.startswith("get_codes_"):
                base_email = data.replace("get_codes_", "")
                keyboard = await create_email_variants_for_codes_keyboard(base_email)
                await send_telegram_message(
                    chat_id,
                    f"📧 <b>Выберите вариант email</b>\n\n"
                    f"Базовый email: {base_email}\n\n"
                    "Выберите вариант email для поиска в содержимом писем:",
                    keyboard
                )
            
            elif data.startswith("search_codes_"):
                parts = data.replace("search_codes_", "").split("_", 1)
                if len(parts) == 2:
                    base_email = parts[0]
                    target_email = parts[1]
                    
                    # Show loading message
                    await send_telegram_message(
                        chat_id,
                        f"🔍 <b>Поиск кодов...</b>\n\n"
                        f"📧 Базовый email: {base_email}\n"
                        f"🎯 Поиск по: {target_email}\n\n"
                        "⏳ Ищу новые письма с кодами и ссылками..."
                    )
                    
                    # Get email settings
                    settings = await db.email_settings.find_one({"email": base_email})
                    if not settings:
                        await send_telegram_message(
                            chat_id,
                            f"❌ Настройки для {base_email} не найдены"
                        )
                    else:
                        # Get codes from email
                        email_settings = EmailSettings(**settings)
                        result = await get_email_codes_imap(email_settings, target_email=target_email)
                        
                        # Format response
                        response_text = f"📬 <b>Результаты поиска</b>\n\n"
                        response_text += f"📧 Email: {target_email}\n"
                        response_text += f"🕒 Время поиска: {datetime.now().strftime('%H:%M:%S')}\n\n"
                        
                        if result["codes"]:
                            response_text += f"🔑 <b>Найденные коды:</b>\n"
                            for code in result["codes"]:
                                response_text += f"   <code>{code}</code>\n"
                            response_text += "\n"
                        
                        if result["links"]:
                            response_text += f"🔗 <b>Ссылки подтверждения:</b>\n"
                            for i, link in enumerate(result["links"][:3], 1):  # Show first 3 links
                                response_text += f"   {i}. <code>{link}</code>\n"
                            if len(result["links"]) > 3:
                                response_text += f"   ... и еще {len(result['links']) - 3} ссылок\n"
                            response_text += "\n"
                        
                        if result["email_content"]:
                            # Show first 300 chars of email content
                            content = result["email_content"][:300] + "..." if len(result["email_content"]) > 300 else result["email_content"]
                            response_text += f"📧 <b>Содержимое письма:</b>\n<pre>{content}</pre>\n\n"
                        
                        if not result["codes"] and not result["links"]:
                            response_text += "❌ <b>Коды и ссылки не найдены</b>\n\n"
                            response_text += "Возможные причины:\n"
                            response_text += "• Нет новых писем за последние 30 минут\n"
                            response_text += "• Письма не содержат кодов подтверждения\n"
                            response_text += "• Письма не упоминают указанный email\n"
                        
                        keyboard = {"inline_keyboard": [
                            [{"text": "🔄 Повторить поиск", "callback_data": f"search_codes_{base_email}_{target_email}"}],
                            [{"text": "🔙 Выбор варианта", "callback_data": f"get_codes_{base_email}"}],
                            [{"text": "🔙 Главное меню", "callback_data": "main_menu"}]
                        ]}
                        
                        await send_telegram_message(chat_id, response_text, keyboard)
            
            elif data == "main_menu":
                keyboard = await create_main_keyboard()
                await send_telegram_message(chat_id, "🤖 Главное меню:", keyboard)
                user_states[chat_id] = {"state": "main_menu"}
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error"}

# Web API routes with pagination
@api_router.post("/emails")
async def add_email(request: AddEmailRequest):
    """Add email and generate variants"""
    # Check if email is gmail and validate length
    if '@gmail.com' in request.email.lower():
        local_part = request.email.split('@')[0]
        if len(local_part) > 20:
            return {"error": "Слишком большой логин для генерации вариантов с точкой (максимум 20 символов)", "variants": [request.email]}
    
    variants = generate_email_variants(request.email)
    
    email_account = EmailAccount(
        base_email=request.email,
        variants=variants,
        user_id="web_user"
    )
    
    await db.emails.insert_one(email_account.dict())
    return {"message": "Email added", "variants": variants}

@api_router.delete("/emails/{email_id}")
async def delete_email(email_id: str):
    """Delete email account"""
    result = await db.emails.delete_one({"id": email_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Email not found")
    return {"message": "Email deleted successfully"}

@api_router.get("/emails/available")
async def get_available_emails(page: int = Query(1, ge=1), per_page: int = Query(100, ge=1, le=200)):
    """Get available (unused) email variants with numbering for generation selector"""
    skip = (page - 1) * per_page
    
    # Get all emails with their variants and used_variants
    emails = await db.emails.find({"user_id": "web_user"}).to_list(1000)
    
    available_variants = []
    global_counter = 1
    
    for email_doc in emails:
        base_email = email_doc.get('base_email', '')
        variants = email_doc.get('variants', [])
        used_variants = set(email_doc.get('used_variants', []))
        
        # Find email in the main list to get its number
        email_number = None
        all_emails = await db.emails.find({"user_id": "web_user"}).to_list(1000)
        for idx, email_item in enumerate(all_emails, 1):
            if email_item.get('base_email') == base_email:
                email_number = idx
                break
        
        # Add available variants (not in used_variants)
        for variant in variants:
            if variant not in used_variants:
                available_variants.append({
                    'email': variant,
                    'base_email': base_email,
                    'email_number': email_number,
                    'global_index': global_counter
                })
                global_counter += 1
    
    # Apply pagination
    total = len(available_variants)
    paginated_variants = available_variants[skip:skip + per_page]
    
    return {
        "items": paginated_variants,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }

@api_router.get("/emails")
async def get_emails(page: int = Query(1, ge=1), per_page: int = Query(100, ge=1, le=200)):
    """Get emails with pagination"""
    skip = (page - 1) * per_page
    emails = await db.emails.find({"user_id": "web_user"}).skip(skip).limit(per_page).to_list(per_page)
    total = await db.emails.count_documents({"user_id": "web_user"})
    
    for email in emails:
        if '_id' in email:
            email['_id'] = str(email['_id'])
    
    return {
        "items": emails,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }

@api_router.post("/templates/simple")
async def create_simple_template(request: CreateSimpleTemplateRequest):
    """Create simple template"""
    template = AccountTemplate(
        name=request.name,
        fields=request.fields,
        user_id="web_user"
    )
    await db.templates.insert_one(template.dict())
    return {"message": "Template created", "id": template.id}

@api_router.get("/templates")
async def get_templates(page: int = Query(1, ge=1), per_page: int = Query(30, ge=1, le=100)):
    """Get templates with pagination"""
    skip = (page - 1) * per_page
    templates = await db.templates.find({"user_id": "web_user"}).skip(skip).limit(per_page).to_list(per_page)
    total = await db.templates.count_documents({"user_id": "web_user"})
    
    for template in templates:
        if '_id' in template:
            template['_id'] = str(template['_id'])
    
    return {
        "items": templates,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }

@api_router.delete("/templates/{template_id}")
async def delete_template(template_id: str):
    """Delete template"""
    result = await db.templates.delete_one({"id": template_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"message": "Template deleted successfully"}

@api_router.post("/accounts/generate")
async def generate_account(request: CreateAccountRequest):
    """Generate new account"""
    template = await db.templates.find_one({"id": request.template_id})
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    template_obj = AccountTemplate(**template)
    account_data = generate_account_data(template_obj, request.email_variant)
    
    generated_account = GeneratedAccount(
        email=request.email_variant,
        username=account_data.get('username', ''),
        password=account_data.get('password', ''),
        phone=account_data.get('phone'),
        first_name=account_data.get('first_name'),
        last_name=account_data.get('last_name'),
        birth_date=account_data.get('birth_date'),
        additional_data=account_data,
        template_used=template_obj.name,
        user_id="web_user"
    )
    
    # Mark email variant as used
    await db.emails.update_one(
        {"variants": request.email_variant},
        {"$addToSet": {"used_variants": request.email_variant}}
    )
    
    await db.accounts.insert_one(generated_account.dict())
    return generated_account

@api_router.get("/accounts")
async def get_accounts(page: int = Query(1, ge=1), per_page: int = Query(30, ge=1, le=100)):
    """Get accounts with pagination and email numbers"""
    skip = (page - 1) * per_page
    accounts = await db.accounts.find({"user_id": "web_user"}).skip(skip).limit(per_page).to_list(per_page)
    total = await db.accounts.count_documents({"user_id": "web_user"})
    
    # Get all emails to determine email numbers
    all_emails = await db.emails.find({"user_id": "web_user"}).to_list(1000)
    email_to_number = {}
    for idx, email_doc in enumerate(all_emails, 1):
        base_email = email_doc.get('base_email', '')
        email_to_number[base_email] = idx
    
    for account in accounts:
        if '_id' in account:
            account['_id'] = str(account['_id'])
        
        # Add email number to account
        account_email = account.get('email', '')
        # Find the base email for this account email (could be a variant)
        email_number = None
        for base_email, variants in [(e.get('base_email'), e.get('variants', [])) for e in all_emails]:
            if account_email in variants or account_email == base_email:
                email_number = email_to_number.get(base_email)
                break
        
        account['email_number'] = email_number
    
    return {
        "items": accounts,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }

@api_router.delete("/accounts/clear")
async def clear_all_accounts():
    """Clear all generated accounts and restore all email variants as available"""
    try:
        # Delete all accounts from the database
        result = await db.accounts.delete_many({})
        
        # Clear all used_variants from emails to make them all available again
        await db.emails.update_many(
            {"user_id": "web_user"},
            {"$set": {"used_variants": []}}
        )
        
        return {
            "message": "All accounts cleared successfully and email variants restored",
            "deleted_count": result.deleted_count
        }
    except Exception as e:
        logger.error(f"Error clearing accounts: {e}")
        raise HTTPException(status_code=500, detail="Error clearing accounts")

@api_router.delete("/accounts/{account_id}")
async def delete_account(account_id: str):
    """Delete account and restore email variant if not used"""
    # First get the account to get the email
    account = await db.accounts.find_one({"id": account_id})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Delete the account
    result = await db.accounts.delete_one({"id": account_id})
    
    # If account was not marked as used, restore the email variant to available pool
    if not account.get("used", False):
        email_variant = account.get("email")
        if email_variant:
            # Remove from used_variants to make it available again
            await db.emails.update_one(
                {"variants": email_variant},
                {"$pull": {"used_variants": email_variant}}
            )
    
    return {"message": "Account deleted successfully"}

@api_router.put("/accounts/{account_id}/toggle-used")
async def toggle_account_used(account_id: str):
    """Toggle account used status"""
    account = await db.accounts.find_one({"id": account_id})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    new_used_status = not account.get("used", False)
    await db.accounts.update_one(
        {"id": account_id},
        {"$set": {"used": new_used_status}}
    )
    
    return {"message": "Account status updated", "used": new_used_status}

@api_router.post("/email-settings")
async def add_email_settings(request: EmailSettingsRequest):
    """Add email IMAP settings"""
    imap_configs = {
        "outlook": {"server": "outlook.office365.com", "port": 993},
        "hotmail": {"server": "outlook.office365.com", "port": 993},
        "gmail": {"server": "imap.gmail.com", "port": 993}
    }
    
    config = imap_configs.get(request.provider.lower())
    if not config:
        raise HTTPException(status_code=400, detail="Unsupported provider")
    
    encrypted_password = encrypt_password(request.app_password)
    
    email_settings = EmailSettings(
        email=request.email,
        provider=request.provider,
        encrypted_password=encrypted_password,
        imap_server=config["server"],
        imap_port=config["port"],
        user_id="web_user"
    )
    
    await db.email_settings.insert_one(email_settings.dict())
    return {"message": "Email settings added"}

@api_router.get("/email-settings")
async def get_email_settings():
    """Get all email settings for web user"""
    settings = await db.email_settings.find({"user_id": "web_user"}, {"_id": 0}).to_list(100)
    # Remove encrypted passwords from response
    for setting in settings:
        setting.pop('encrypted_password', None)
    return {"settings": settings}

@api_router.post("/debug-recent-emails")
async def debug_recent_emails(request: GetCodeRequest):
    """Debug: show recent emails for testing"""
    try:
        base_email = request.email
        settings = await db.email_settings.find_one({"email": base_email})
        if not settings:
            raise HTTPException(status_code=404, detail="Email settings not found")
        
        email_settings = EmailSettings(**settings)
        
        try:
            password = decrypt_password(email_settings.encrypted_password)
            
            # Connect to IMAP
            imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
            imap.login(email_settings.email, password)
            imap.select('INBOX')
            
            # Get last 5 emails
            _, message_ids = imap.search(None, 'ALL')
            recent_messages = message_ids[0].split()[-5:]
            
            emails = []
            for msg_id in recent_messages:
                _, msg_data = imap.fetch(msg_id, '(RFC822)')
                msg = email.message_from_bytes(msg_data[0][1])
                
                subject = msg.get('Subject', 'No Subject')
                from_addr = msg.get('From', 'Unknown')
                date_header = msg.get('Date', '')
                
                # Get body
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            try:
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')[:200]
                                break
                            except:
                                pass
                else:
                    try:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')[:200]
                    except:
                        pass
                
                emails.append({
                    "subject": subject,
                    "from": from_addr,
                    "date": date_header,
                    "body_preview": body
                })
            
            imap.logout()
            
            return {"recent_emails": emails}
            
        except Exception as e:
            return {"error": str(e)}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/test-email-connection")
async def test_email_connection(request: GetCodeRequest):
    """Test email connection"""
    try:
        base_email = request.email
        settings = await db.email_settings.find_one({"email": base_email})
        if not settings:
            raise HTTPException(status_code=404, detail="Email settings not found")
        
        email_settings = EmailSettings(**settings)
        
        # Test connection
        try:
            password = decrypt_password(email_settings.encrypted_password)
            
            # Determine correct IMAP settings
            if "@gmail.com" in email_settings.email.lower():
                imap_server = "imap.gmail.com"
                imap_port = 993
            elif "@outlook.com" in email_settings.email.lower() or "@hotmail.com" in email_settings.email.lower():
                imap_server = "outlook.office365.com"
                imap_port = 993
            else:
                imap_server = email_settings.imap_server
                imap_port = email_settings.imap_port
            
            # Test connection
            imap = imaplib.IMAP4_SSL(imap_server, imap_port)
            result = imap.login(email_settings.email, password)
            imap.select('INBOX')
            _, message_count = imap.search(None, 'ALL')
            imap.logout()
            
            return {
                "status": "success",
                "message": f"Подключение успешно! Найдено {len(message_count[0].split()) if message_count[0] else 0} писем",
                "server": f"{imap_server}:{imap_port}",
                "email": email_settings.email
            }
            
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Ошибка подключения: {str(e)}",
                "server": f"{imap_server}:{imap_port}",
                "email": email_settings.email
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/codes/get")
async def get_verification_codes(request: GetCodeRequest):
    """Get verification codes and links from email for specific target email"""
    # Get base email settings (without dots)
    base_email = request.email
    settings = await db.email_settings.find_one({"email": base_email})
    if not settings:
        raise HTTPException(status_code=404, detail="Email settings not found")
    
    email_settings = EmailSettings(**settings)
    
    # Use target_email (with dots) to search in email content
    target_email = request.target_email or request.email
    result = await get_email_codes_imap(email_settings, target_email=target_email)
    
    return {
        "email": target_email,  # Return the target email 
        "codes": result["codes"],
        "links": result["links"],
        "email_content": result["email_content"]
    }

@api_router.post("/accounts/{account_id}/save")
async def save_account_to_saved(account_id: str, request: SaveAccountRequest):
    """Save account to saved accounts table"""
    logger.info(f"Saving account {account_id} with request data: {request.dict()}")
    
    # Find the original account
    account = await db.accounts.find_one({"id": account_id})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Check if already saved
    existing_saved = await db.saved_accounts.find_one({"original_account_id": account_id})
    if existing_saved:
        return {"message": "Account already saved", "saved_account_id": existing_saved["id"]}
    
    # Create saved account
    saved_account = SavedAccount(
        email=account.get("email", ""),
        username=account.get("username", ""),
        password=account.get("password", ""),
        phone=account.get("phone"),
        first_name=account.get("first_name"),
        last_name=account.get("last_name"),
        birth_date=account.get("birth_date"),
        additional_data=account.get("additional_data", {}),
        template_used=account.get("template_used", ""),
        original_account_id=account_id,
        user_id=account.get("user_id", "web_user"),
        notes=request.notes,
        email_results=request.email_results  # Save email results (codes, links, content)
    )
    
    logger.info(f"Created saved account with email_results: {saved_account.email_results}")
    
    await db.saved_accounts.insert_one(saved_account.dict())
    return {"message": "Account saved successfully", "saved_account_id": saved_account.id}

@api_router.get("/saved-accounts")
async def get_saved_accounts(page: int = Query(1, ge=1), per_page: int = Query(100, ge=1, le=200)):
    """Get saved accounts with pagination and email numbers"""
    skip = (page - 1) * per_page
    
    accounts = await db.saved_accounts.find({"user_id": "web_user"}, {"_id": 0}).skip(skip).limit(per_page).to_list(per_page)
    total = await db.saved_accounts.count_documents({"user_id": "web_user"})
    
    # Get all emails to determine email numbers
    all_emails = await db.emails.find({"user_id": "web_user"}).to_list(1000)
    email_to_number = {}
    for idx, email_doc in enumerate(all_emails, 1):
        base_email = email_doc.get('base_email', '')
        email_to_number[base_email] = idx
    
    for account in accounts:
        # Add email number to account
        account_email = account.get('email', '')
        # Find the base email for this account email (could be a variant)
        email_number = None
        for base_email, variants in [(e.get('base_email'), e.get('variants', [])) for e in all_emails]:
            if account_email in variants or account_email == base_email:
                email_number = email_to_number.get(base_email)
                break
        
        account['email_number'] = email_number
    
    return PaginatedResponse(
        items=accounts,
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page
    )

@api_router.delete("/saved-accounts/{saved_account_id}")
async def delete_saved_account(saved_account_id: str):
    """Delete saved account"""
    result = await db.saved_accounts.delete_one({"id": saved_account_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Saved account not found")
    return {"message": "Saved account deleted successfully"}

@api_router.get("/export/csv")
async def export_csv():
    """Export accounts to CSV"""
    accounts = await db.accounts.find({"user_id": "web_user"}).to_list(1000)
    
    output = StringIO()
    writer = csv.writer(output)
    
    writer.writerow(['Email', 'Username', 'Password', 'Phone', 'First_Name', 'Last_Name', 'Birth_Date', 'Template', 'Created', 'Used'])
    
    for account in accounts:
        writer.writerow([
            account.get('email', ''),
            account.get('username', ''),
            account.get('password', ''),
            account.get('phone', ''),
            account.get('first_name', ''),
            account.get('last_name', ''),
            account.get('birth_date', ''),
            account.get('template_used', ''),
            str(account.get('created_at', ''))[:19],
            account.get('used', False)
        ])
    
    return {"csv_data": output.getvalue()}

@api_router.get("/export/json")
async def export_json():
    """Export accounts to JSON"""
    accounts = await db.accounts.find({"user_id": "web_user"}).to_list(1000)
    for account in accounts:
        if '_id' in account:
            account['_id'] = str(account['_id'])
    return {"accounts": accounts}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)