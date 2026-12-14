import json
import os
from pathlib import Path
import httpx
import pandas as pd
import streamlit as st
import joblib
from maintai import DATA, Cycle, predict, cycles

st.set_page_config(page_title="MaintAI · Atelier CNC",layout="wide")
st.caption("MAINTAI   /   ATELIER CNC                                  •   MODE EXPÉRIMENTAL")
st.title("Surveillance des cycles")
report = json.loads(Path("metrics.json").read_text())
m = report['modele']
st.warning(f"Rappel au test {m['rappel']:.1%} · {m['pannes_manquees']} pannes manquées. Validation humaine indispensable.")
sim,hist,perf = st.tabs(["Simulateur","Historique CSV","Évaluation"])
bundle = st.cache_resource(joblib.load)("models.joblib")
labels = dict(TWF="Usure de l’outil",HDF="Dissipation thermique",PWF="Puissance",OSF="Surcharge",RNF="Panne aléatoire")
with sim:
    a,b = st.columns([2,3],gap="large")
    with a:
        source = st.radio("Moteur",["Local","API locale"],horizontal=True)
        product = st.selectbox("Gamme",list("LMH"))
        air = st.slider("Air (K)",290.,310.,302.1,.1)
        process = st.slider("Procédé (K)",300.,320.,309.8,.1)
        rpm = st.slider("Rotation (tr/min)",900,3200,1250)
        torque = st.slider("Couple (Nm)",0.,100.,64.,.1)
        wear = st.slider("Usure (min)",0,260,213)
    with b:
        row = Cycle(type=product,air=air,process=process,rpm=rpm,torque=torque,wear=wear)
        try:
            if source=="Local":
                result = predict([row],bundle)[0]
            else:
                response = httpx.post("http://127.0.0.1:8000/predict",json=row.model_dump(),
                    headers={"X-API-Key":os.getenv("MAINTAI_API_KEY","")},trust_env=False)
                response.raise_for_status()
                result = response.json()
        except httpx.HTTPError:
            st.error("Vérifiez le serveur et la clé MAINTAI_API_KEY.")
        else:
            with st.container(border=True):
                st.subheader("Analyse du cycle")
                p = result['probability']
                st.metric("Score de panne",f"{p:.1%}")
                st.progress(p)
                st.caption(f"Seuil d’alerte {bundle[-1]:.0%} · score non calibré")
                if result['alert']:
                    st.error("Alerte · hypothèse à vérifier — "+labels[result['mode']])
                else:
                    st.info("Aucune alerte du modèle sur ce cycle.")
                left,right = st.columns(2)
                left.metric("Estimation CatBoost",f"{result['rul_proxy_min']} min")
                right.metric("Marge calculée",f"{240-wear if wear<240 else 0} min")
                st.caption("Ces durées concernent le seuil de 240 min d’usure. La date de panne réelle reste inconnue.")
with hist:
    file = st.file_uploader("CSV AI4I ou colonnes du simulateur en anglais",type="csv")
    try:
        rows = cycles(pd.read_csv(file or DATA))
        if not rows:
            raise ValueError("Fichier vide")
        frame = pd.DataFrame([r.model_dump() for r in rows])
        out = frame.join(pd.DataFrame(predict(rows,bundle)))
        st.subheader(f"{len(out):,} cycles · {out.alert.sum()} alertes simulées")
        st.line_chart(out,y=st.selectbox("Grandeur",["probability","wear","torque","rpm","air","process"]),height=220)
        if st.checkbox("Alertes uniquement"):
            out = out[out.alert]
        st.dataframe(out)
        st.download_button("Exporter la sélection",out.to_csv(index=False),"cycles.csv")
        st.caption("Traitement local dans l’ordre du fichier. Le CSV de démonstration inclut les données d’entraînement.")
    except (ValueError,KeyError) as exc:
        st.error(f"CSV invalide · {exc}")
with perf:
    st.subheader("Test sur 2 000 cycles AI4I")
    st.dataframe(pd.DataFrame({"Modèles":m,"Règles":report['reference']}))
    st.write("Diagnostic isolé sur les lignes à mode unique",report['diagnostic'])
    st.caption("Le F1 ne mesure pas la chaîne complète. La régression reproduit une formule théorique.")

