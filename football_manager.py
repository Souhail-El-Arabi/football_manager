import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

conn = mysql.connector.connect(host="localhost", user="root", password="")
cur = conn.cursor()

cur.execute("CREATE DATABASE IF NOT EXISTS football")
cur.execute("USE football")
cur.execute("CREATE TABLE IF NOT EXISTS equipes (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50) UNIQUE)")
cur.execute("CREATE TABLE IF NOT EXISTS joueurs (id INT AUTO_INCREMENT PRIMARY KEY, nom VARCHAR(50), equipe_id INT, buts INT DEFAULT 0, FOREIGN KEY (equipe_id) REFERENCES equipes(id) ON DELETE CASCADE)")
cur.execute("CREATE TABLE IF NOT EXISTS matchs (id INT AUTO_INCREMENT PRIMARY KEY, equipe1 INT, equipe2 INT, score1 INT, score2 INT, FOREIGN KEY (equipe1) REFERENCES equipes(id) ON DELETE CASCADE, FOREIGN KEY (equipe2) REFERENCES equipes(id) ON DELETE CASCADE)")
conn.commit()


def select_all(sql):
    cur.execute(sql)
    return cur.fetchall()


def exec_sql(sql, params):
    cur.execute(sql, params)
    conn.commit()


def get_eq_id(nom_eq: str) -> Optional[int]:
    cur.execute("SELECT id FROM equipes WHERE nom=%s", (nom_eq,))
    r = cur.fetchone()
    if r:
        return r[0]
    return None


def vider_tableau(t):
    for i in t.get_children():
        t.delete(i)


def add_equipe():
    n = entry_eq.get().strip()
    if n == "":
        messagebox.showwarning("!", "nom vide")
        return
    try:
        exec_sql("INSERT INTO equipes (nom) VALUES (%s)", (n,))
    except:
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
    exec_sql("INSERT INTO joueurs (nom, equipe_id) VALUES (%s, %s)", (n, eid))
    entry_joueur.delete(0, tk.END)
    refresh_all()


def add_but():
    sel = tbl_joueurs.selection()
    if len(sel) == 0:
        messagebox.showwarning("!", "choisis un joueur")
        return
    jid = tbl_joueurs.item(sel[0])["values"][0]
    exec_sql("UPDATE joueurs SET buts = buts + 1 WHERE id=%s", (jid,))
    refresh_all()


def suppr_ligne(t, table):
    sel = t.selection()
    if len(sel) == 0:
        messagebox.showwarning("!", "selectionne une ligne")
        return
    if not messagebox.askyesno("ok?", "supprimer ?"):
        return
    row_id = t.item(sel[0])["values"][0]
    exec_sql("DELETE FROM " + table + " WHERE id=%s", (row_id,))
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

    noms = []
    for r in select_all("SELECT nom FROM equipes"):
        noms.append(r[0])

    cb_eq_joueur["values"] = noms


root = tk.Tk()
root.title("Football Manager")
root.geometry("720x600")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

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

refresh_all()
root.mainloop()