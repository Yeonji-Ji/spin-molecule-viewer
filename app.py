import os
import io
import base64
import time
from flask import Flask, g, render_template, request, jsonify
import mysql.connector
from rdkit import Chem
from rdkit.Chem import Draw, Descriptors, rdMolDescriptors, DataStructs
from rdkit.Chem import rdFingerprintGenerator

REFERENCE_SMILES = "CC1(C)CC(=CC1)c1ccnc(-c2cccc(-c3ccnc(-c4cc(C5(C)CC(=CC5)C)ccn4)n3)n2)n1"
REFERENCE_NAME = "CyMe\u2084BTBP"

config = {
    "database": {
        "user": "root",
        "password": os.environ.get("MYSQL_ROOT_PASSWORD"),
        "host": "db",
        "database": "molviewer",
    },
}

app = Flask(__name__)


def create_connection():
    return mysql.connector.connect(
        host=config["database"]["host"],
        user=config["database"]["user"],
        password=config["database"]["password"],
        database=config["database"]["database"],
    )


def init_db():
    for _ in range(10):
        try:
            conn = mysql.connector.connect(
                host=config["database"]["host"],
                user=config["database"]["user"],
                password=config["database"]["password"],
            )
            cursor = conn.cursor()
            cursor.execute("CREATE DATABASE IF NOT EXISTS molviewer")
            cursor.execute("USE molviewer")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    smiles TEXT NOT NULL,
                    mw FLOAT,
                    logp FLOAT,
                    hbd INT,
                    hba INT,
                    sa_score FLOAT,
                    tanimoto FLOAT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            cursor.close()
            conn.close()
            return
        except Exception:
            time.sleep(3)


with app.app_context():
    init_db()


@app.before_request
def before_request():
    g.connection = create_connection()
    g.cursor = g.connection.cursor(dictionary=True)


@app.after_request
def after_request(response):
    if hasattr(g, 'cursor') and g.cursor:
        g.cursor.close()
    if hasattr(g, 'connection') and g.connection:
        g.connection.close()
    return response


def compute_sa_score(mol):
    try:
        from rdkit.Chem import RDConfig
        import sys
        sys.path.append(os.path.join(RDConfig.RDContribDir, 'SA_Score'))
        import sascorer
        return round(sascorer.calculateScore(mol), 3)
    except Exception:
        n_rings = rdMolDescriptors.CalcNumRings(mol)
        n_stereo = len(Chem.FindMolChiralCenters(mol, includeUnassigned=True))
        score = 1.0 + 0.3 * n_rings + 0.2 * n_stereo
        return round(min(score, 10.0), 3)


def compute_tanimoto(mol):
    ref_mol = Chem.MolFromSmiles(REFERENCE_SMILES)
    if ref_mol is None:
        return None
    fpgen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fp1 = fpgen.GetFingerprint(mol)
    fp2 = fpgen.GetFingerprint(ref_mol)
    return round(DataStructs.TanimotoSimilarity(fp1, fp2), 4)


def mol_to_image_b64(mol, size=(300, 300)):
    img = Draw.MolToImage(mol, size=size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@app.route("/")
def index():
    return render_template("index.html", reference_name=REFERENCE_NAME)


@app.route("/analyze", methods=["POST"])
def analyze():
    smiles = request.form.get("smiles", "").strip()
    if not smiles:
        return jsonify({"error": "No SMILES provided."}), 400

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return jsonify({"error": "Invalid SMILES string."}), 400

    mw = round(Descriptors.MolWt(mol), 3)
    logp = round(Descriptors.MolLogP(mol), 3)
    hbd = rdMolDescriptors.CalcNumHBD(mol)
    hba = rdMolDescriptors.CalcNumHBA(mol)
    sa = compute_sa_score(mol)
    tanimoto = compute_tanimoto(mol)
    img_b64 = mol_to_image_b64(mol)

    g.cursor.execute("SELECT id FROM history WHERE smiles = %s LIMIT 1", (smiles,))
    existing = g.cursor.fetchone()
    if not existing:
        g.cursor.execute(
            "INSERT INTO history (smiles, mw, logp, hbd, hba, sa_score, tanimoto) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (smiles, mw, logp, hbd, hba, sa, tanimoto)
        )
        g.connection.commit()

    return jsonify({
        "smiles": smiles,
        "image": img_b64,
        "mw": mw,
        "logp": logp,
        "hbd": hbd,
        "hba": hba,
        "sa_score": sa,
        "tanimoto": tanimoto,
        "reference": REFERENCE_NAME,
    })


@app.route("/history")
def history():
    g.cursor.execute(
        "SELECT id, smiles, mw, logp, hbd, hba, sa_score, tanimoto, created_at "
        "FROM history ORDER BY created_at DESC LIMIT 50"
    )
    rows = g.cursor.fetchall()
    return render_template("history.html", rows=rows, reference_name=REFERENCE_NAME)


@app.route("/history/<int:row_id>", methods=["DELETE"])
def delete_row(row_id):
    g.cursor.execute("DELETE FROM history WHERE id = %s", (row_id,))
    g.connection.commit()
    return jsonify({"ok": True})


@app.route("/history", methods=["DELETE"])
def clear_history():
    g.cursor.execute("TRUNCATE TABLE history")
    g.connection.commit()
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
