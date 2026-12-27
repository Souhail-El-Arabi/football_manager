import mysql.connector

# connexion mysql (xampp, root sans mot de passe)
conn = mysql.connector.connect(host="localhost", user="root", password="")
cur = conn.cursor()

cur.execute("CREATE DATABASE IF NOT EXISTS football")
cur.execute("USE football")
cur.execute("CREATE TABLE IF NOT EXISTS equipes (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50) UNIQUE)")
cur.execute("CREATE TABLE IF NOT EXISTS joueurs (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50), equipe_id INT, buts INT DEFAULT 0)")
cur.execute("CREATE TABLE IF NOT EXISTS matchs (id INT AUTO_INCREMENT PRIMARY KEY, equipe1 INT, equipe2 INT, score1 INT, score2 INT)")
conn.commit()
