import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

conn = mysql.connector.connect(host="localhost", user="root", password="")
cur = conn.cursor()

# desactiver autocommit pour gerer les transactions
cur.execute("SET autocommit=0")
cur.execute("SELECT @@autocommit")
print("autocommit =", cur.fetchone()[0])

cur.execute("CREATE DATABASE IF NOT EXISTS football")
cur.execute("USE football")
cur.execute("CREATE TABLE IF NOT EXISTS equipes (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50) UNIQUE)")
cur.execute("CREATE TABLE IF NOT EXISTS joueurs (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50), equipe_id INT, buts INT DEFAULT 0, FOREIGN KEY (equipe_id) REFERENCES equipes(id) ON DELETE CASCADE)")
cur.execute("CREATE TABLE IF NOT EXISTS matchs (id INT AUTO_INCREMENT PRIMARY KEY, equipe1 INT, equipe2 INT, score1 INT, score2 INT, FOREIGN KEY (equipe1) REFERENCES equipes(id) ON DELETE CASCADE, FOREIGN KEY (equipe2) REFERENCES equipes(id) ON DELETE CASCADE)")
conn.commit()


def select_all(sql):
    cur.execute(sql)
    return cur.fetchall()


def transaction(sql, params):
    # commit si ca marche, rollback sinon
    try:
        cur.execute(sql, params)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print("erreur sql :", e)
        return False


def get_eq_id(nom_eq: str) -> Optional[int]:
    cur.execute("SELECT id FROM equipes WHERE nom=%s", (nom_eq,))
    r = cur.fetchone()
    if r:
        return r[0]
    return None


def vider_tableau(t):
    for i in t.get_children():
        t.delete(i)


def stats_equipe(eq_id, matchs) -> tuple:
    # retourne joues, points, bp, bc
    joues = 0
    points = 0
    bp = 0
    bc = 0

    for m in matchs:
        if m[0] == eq_id:
            joues = joues + 1
            bp = bp + m[2]
            bc = bc + m[3]
            if m[2] > m[3]:
                points = points + 3
            elif m[2] == m[3]:
                points = points + 1
        if m[1] == eq_id:
            joues = joues + 1
            bp = bp + m[3]
            bc = bc + m[2]
            if m[3] > m[2]:
                points = points + 3
            elif m[3] == m[2]:
                points = points + 1

    return joues, points, bp, bc


def calc_classement():
    equipes = select_all("SELECT id, nom FROM equipes")
    matchs = select_all("SELECT equipe1, equipe2, score1, score2 FROM matchs")

    lignes = []
    for eq in equipes:
        eq_id = eq[0]
        nom = eq[1]
        joues, points, bp, bc = stats_equipe(eq_id, matchs)
        lignes.append([nom, joues, points, bp, bc])

    # tri a bulles par points puis diff de buts
    n = len(lignes)
    for i in range(n):
        for j in range(n - 1):
            a = lignes[j]
            b = lignes[j + 1]
            diff_a = a[3] - a[4]
            diff_b = b[3] - b[4]

            if b[2] > a[2]:
                lignes[j], lignes[j + 1] = lignes[j + 1], lignes[j]
            elif b[2] == a[2] and diff_b > diff_a:
                lignes[j], lignes[j + 1] = lignes[j + 1], lignes[j]

    return lignes


def add_equipe():
    n = entry_eq.get().strip()
    if n == "":
        messagebox.showwarning("!", "nom vide")
        return
    if not transaction("INSERT INTO equipes (nom) VALUES (%s)", (n,)):
        messagebox.showwarning("!", "equipe deja existante")
        return
    entry_eq.delete(0, tk.END)
    refresh_all()


def add_joueur():
    n = entry_joueur.get().strip()
    eq = cb_eq_joueur.get()
    if n == "" or eq == "":
        messagebox.showwarning("!", "remplis les champs")
        return
    eid = get_eq_id(eq)
    if eid is None:
        return
    transaction("INSERT INTO joueurs (nom, equipe_id) VALUES (%s, %s)", (n, eid))
    entry_joueur.delete(0, tk.END)
    refresh_all()


def add_but():
    sel = tbl_joueurs.selection()
    if len(sel) == 0:
        messagebox.showwarning("!", "choisis un joueur")
        return
    jid = tbl_joueurs.item(sel[0])["values"][0]
    transaction("UPDATE joueurs SET buts = buts + 1 WHERE id=%s", (jid,))
    refresh_all()


def add_match():
    e1 = cb_match1.get()
    e2 = cb_match2.get()
    s1 = entry_s1.get().strip()
    s2 = entry_s2.get().strip()

    if e1 == "" or e2 == "":
        messagebox.showwarning("!", "choisis les 2 equipes")
        return
    if e1 == e2:
        messagebox.showwarning("!", "pas la meme equipe")
        return
    if s1 == "" or s2 == "" or not s1.isdigit() or not s2.isdigit():
        messagebox.showwarning("!", "scores invalides")
        return

    id1 = get_eq_id(e1)
    id2 = get_eq_id(e2)
    if id1 is None or id2 is None:
        return

    transaction("INSERT INTO matchs (equipe1, equipe2, score1, score2) VALUES (%s,%s,%s,%s)",
                (id1, id2, int(s1), int(s2)))
    entry_s1.delete(0, tk.END)
    entry_s2.delete(0, tk.END)
    refresh_all()


def suppr_ligne(t, table):
    sel = t.selection()
    if len(sel) == 0:
        messagebox.showwarning("!", "selectionne une ligne")
        return
    if not messagebox.askyesno("ok?", "supprimer ?"):
        return
    row_id = t.item(sel[0])["values"][0]
    transaction("DELETE FROM " + table + " WHERE id=%s", (row_id,))
    refresh_all()


def refresh_all():
    vider_tableau(tbl_equipes)
    for r in select_all("SELECT id, nom FROM equipes"):
        tbl_equipes.insert("", "end", values=r)

    vider_tableau(tbl_joueurs)
    q = """SELECT j.id, j.nom, e.nom, j.buts
           FROM joueurs j, equipes e
           WHERE j.equipe_id = e.id
           ORDER BY j.buts DESC"""
    for r in select_all(q):
        tbl_joueurs.insert("", "end", values=r)

    vider_tableau(tbl_matchs)
    q = """SELECT m.id, a.nom, m.score1, m.score2, b.nom
           FROM matchs m, equipes a, equipes b
           WHERE m.equipe1 = a.id AND m.equipe2 = b.id"""
    for r in select_all(q):
        tbl_matchs.insert("", "end", values=r)

    vider_tableau(tbl_classement)
    for r in calc_classement():
        tbl_classement.insert("", "end", values=r)

    noms = []
    for r in select_all("SELECT nom FROM equipes"):
        noms.append(r[0])

    cb_eq_joueur["values"] = noms
    cb_match1["values"] = noms
    cb_match2["values"] = noms


root = tk.Tk()
root.title("Football Manager")
root.geometry("720x600")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

# onglet equipes
tab1 = tk.Frame(notebook, padx=10, pady=10)
notebook.add(tab1, text="Equipes")

tk.Label(tab1, text="Nom equipe").pack()
entry_eq = tk.Entry(tab1)
entry_eq.pack()
tk.Button(tab1, text="Ajouter equipe", command=add_equipe).pack(pady=5)

tbl_equipes = ttk.Treeview(tab1, columns=("id", "nom"), show="headings")
tbl_equipes.heading("id", text="ID")
tbl_equipes.heading("nom", text="Equipe")
tbl_equipes.column("id", width=50)
tbl_equipes.column("nom", width=200)
tbl_equipes.pack(fill="both", expand=True, pady=5)

tk.Button(tab1, text="Supprimer", command=lambda: suppr_ligne(tbl_equipes, "equipes")).pack()

# onglet joueurs
tab2 = tk.Frame(notebook, padx=10, pady=10)
notebook.add(tab2, text="Joueurs")

tk.Label(tab2, text="Nom joueur").pack()
entry_joueur = tk.Entry(tab2)
entry_joueur.pack()

tk.Label(tab2, text="Equipe").pack()
cb_eq_joueur = ttk.Combobox(tab2, state="readonly")
cb_eq_joueur.pack()

tk.Button(tab2, text="Ajouter joueur", command=add_joueur).pack(pady=5)

tbl_joueurs = ttk.Treeview(tab2, columns=("id", "nom", "eq", "buts"), show="headings")
tbl_joueurs.heading("id", text="ID")
tbl_joueurs.heading("nom", text="Joueur")
tbl_joueurs.heading("eq", text="Equipe")
tbl_joueurs.heading("buts", text="Buts")
tbl_joueurs.column("id", width=40)
tbl_joueurs.pack(fill="both", expand=True, pady=5)

tk.Button(tab2, text="+1 but", command=add_but).pack()
tk.Button(tab2, text="Supprimer", command=lambda: suppr_ligne(tbl_joueurs, "joueurs")).pack(pady=2)

# onglet matchs
tab3 = tk.Frame(notebook, padx=10, pady=10)
notebook.add(tab3, text="Matchs")

tk.Label(tab3, text="Equipe 1").pack()
cb_match1 = ttk.Combobox(tab3, state="readonly")
cb_match1.pack()
tk.Label(tab3, text="Score 1").pack()
entry_s1 = tk.Entry(tab3, width=6)
entry_s1.pack()

tk.Label(tab3, text="Equipe 2").pack()
cb_match2 = ttk.Combobox(tab3, state="readonly")
cb_match2.pack()
tk.Label(tab3, text="Score 2").pack()
entry_s2 = tk.Entry(tab3, width=6)
entry_s2.pack()

tk.Button(tab3, text="Enregistrer match", command=add_match).pack(pady=5)

tbl_matchs = ttk.Treeview(tab3, columns=("id", "e1", "s1", "s2", "e2"), show="headings")
tbl_matchs.heading("id", text="ID")
tbl_matchs.heading("e1", text="Equipe 1")
tbl_matchs.heading("s1", text="Score 1")
tbl_matchs.heading("s2", text="Score 2")
tbl_matchs.heading("e2", text="Equipe 2")
tbl_matchs.pack(fill="both", expand=True, pady=5)

tk.Button(tab3, text="Supprimer", command=lambda: suppr_ligne(tbl_matchs, "matchs")).pack()

# onglet classement
tab4 = tk.Frame(notebook, padx=10, pady=10)
notebook.add(tab4, text="Classement")

tbl_classement = ttk.Treeview(tab4, columns=("eq", "j", "pts", "bp", "bc"), show="headings")
tbl_classement.heading("eq", text="Equipe")
tbl_classement.heading("j", text="Joues")
tbl_classement.heading("pts", text="Points")
tbl_classement.heading("bp", text="Buts pour")
tbl_classement.heading("bc", text="Buts contre")
tbl_classement.column("eq", width=120)
tbl_classement.column("j", width=80)
tbl_classement.column("pts", width=80)
tbl_classement.column("bp", width=100)
tbl_classement.column("bc", width=100)
tbl_classement.pack(fill="both", expand=True, pady=5)

refresh_all()
root.mainloop()