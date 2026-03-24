import streamlit as st
from web3 import Web3
import pandas as pd
import time

# --- 1. CONFIGURATION DE LA PAGE ---
# Définit le titre de l'onglet, l'icône et utilise toute la largeur de l'écran
st.set_page_config(page_title="EduChain Ledger", layout="wide", page_icon="🎓")

# Insertion de CSS personnalisé pour améliorer l'interface utilisateur (UI)
# On utilise un thème sombre avec des bordures et des arrondis pour un look moderne
st.markdown("""
    <style>
    .stApp { background-color: #0e1117; color: #ffffff; }
    .metric-container {
        background-color: #161b22;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #30363d;
        text-align: center;
    }
    /* Style personnalisé pour les boutons */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
        transition: 0.3s;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 2. CONNEXION À LA BLOCKCHAIN (WEB3) ---
# URL du nœud RPC (Polygon Amoy Testnet)
rpc_url = "https://rpc-amoy.polygon.technology"
w3 = Web3(Web3.HTTPProvider(rpc_url))

# Adresse du Smart Contract déployé sur la blockchain
contract_address = "0xA99b4d3cb3388733Ad4aba1BC796cEA6F179c81a"

# ABI (Application Binary Interface) : C'est l'interface qui permet à Python 
# de savoir comment communiquer avec les fonctions du Smart Contract
abi = [
    {
        "inputs": [
            {"internalType": "string", "name": "_nom", "type": "string"},
            {"internalType": "string", "name": "_prenom", "type": "string"},
            {"internalType": "uint256", "name": "_age", "type": "uint256"}
        ],
        "name": "saveEtudiant",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getTousLesEtudiants",
        "outputs": [
            {
                "components": [
                    {"internalType": "string", "name": "nom", "type": "string"},
                    {"internalType": "string", "name": "prenom", "type": "string"},
                    {"internalType": "uint256", "name": "age", "type": "uint256"}
                ],
                "internalType": "struct GestionEtudiants.Etudiant[]",
                "name": "",
                "type": "tuple[]"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

# Initialisation de l'objet Contract pour interagir avec les fonctions Solidity
contract = w3.eth.contract(address=contract_address, abi=abi)

# Identifiants de test (Clé privée et adresse publique du portefeuille)
private_key = "8884c30c595a1a78aad9a128a093416b4b44b4a7969f22b780213c5e46db3151"
account_address = "0x2B4b09027e12A46D6503e4a56561B0249317112e"

# --- 3. GESTION DES DONNÉES ET LOGIQUE ---

# Initialisation du Session State pour stocker la liste des étudiants localement
if 'etudiants_list' not in st.session_state:
    st.session_state.etudiants_list = []

def refresh_data():
    """Récupère la liste complète des étudiants depuis la blockchain"""
    try:
        if w3.is_connected():
            # Appel de la fonction 'view' du contrat (ne coûte pas de gaz)
            data = contract.functions.getTousLesEtudiants().call()
            st.session_state.etudiants_list = data
        else:
            st.error("Impossible de se connecter au réseau Polygon.")
    except Exception as e:
        st.error(f"Erreur de lecture Blockchain: {e}")

# Chargement automatique des données au démarrage de l'application
if not st.session_state.etudiants_list:
    refresh_data()

# --- 4. INTERFACE UTILISATEUR (UI) ---

st.title("🎓 Registre Étudiant sur Blockchain")
st.markdown(f"**Contrat:** `{contract_address}`")

# Affichage des indicateurs de performance (Metrics)
col_m1, col_m2, col_m3 = st.columns(3)
with col_m1:
    st.markdown(f"<div class='metric-container'><h3>{len(st.session_state.etudiants_list)}</h3><p>Total Enregistrements</p></div>", unsafe_allow_html=True)
with col_m2:
    status = "🟢 Connecté" if w3.is_connected() else "🔴 Déconnecté"
    st.markdown(f"<div class='metric-container'><h3>Statut Nœud</h3><p>{status}</p></div>", unsafe_allow_html=True)
with col_m3:
    st.markdown(f"<div class='metric-container'><h3>Réseau</h3><p>Polygon Amoy</p></div>", unsafe_allow_html=True)

st.divider()

# Division de l'écran en deux colonnes : Formulaire à gauche, Liste à droite
col_save, col_affiche = st.columns([1, 2], gap="large")

# --- SECTION : ENREGISTREMENT (WRITE) ---
with col_save:
    st.subheader("📝 Nouvel Enregistrement")
    with st.container(border=True):
        # Champs de saisie
        nom = st.text_input("Nom")
        prenom = st.text_input("Prénom")
        age = st.number_input("Âge", 16, 100, 20)
        
        if st.button("🚀 ENREGISTRER"):
            if nom and prenom:
                with st.spinner("Écriture sur la Blockchain en cours..."):
                    try:
                        # 1. Récupérer le Nonce (nombre de transactions du compte)
                        nonce = w3.eth.get_transaction_count(account_address)
                        
                        # 2. Construire la transaction pour la fonction 'saveEtudiant'
                        tx = contract.functions.saveEtudiant(nom, prenom, age).build_transaction({
                            'chainId': 80002, 
                            'gas': 300000, 
                            'gasPrice': w3.eth.gas_price,
                            'nonce': nonce,
                        })
                        
                        # 3. Signer la transaction avec la clé privée
                        signed_tx = w3.eth.account.sign_transaction(tx, private_key=private_key)
                        
                        # 4. Envoyer la transaction signée au réseau
                        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
                        
                        st.success("✅ Transaction envoyée !")
                        
                        # Petite pause pour laisser le temps au bloc d'être miné
                        time.sleep(2) 
                        
                        # Rafraîchir les données et forcer la mise à jour de l'affichage
                        refresh_data()
                        st.rerun() 
                    except Exception as e:
                        st.error(f"Erreur de transaction : {e}")
            else:
                st.warning("Veuillez remplir tous les champs.")

# --- SECTION : AFFICHAGE (READ) ---
with col_affiche:
    st.subheader("📋 Registre Blockchain (Affiche)")
    
    # Bouton manuel pour rafraîchir la liste
    if st.button("🔄 ACTUALISER LA LISTE"):
        refresh_data()
        st.rerun()

    # Si des données existent, on les affiche dans un tableau Pandas stylisé
    if st.session_state.etudiants_list:
        df = pd.DataFrame(st.session_state.etudiants_list, columns=['Nom', 'Prénom', 'Âge'])
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Nom": st.column_config.TextColumn("Nom de Famille"),
                "Prénom": st.column_config.TextColumn("Prénom"),
                "Âge": st.column_config.NumberColumn("Âge", format="%d")
            }
        )
    else:
        st.info("Aucune donnée trouvée. Cliquez sur 'Actualiser' ou enregistrez un étudiant.")

# --- FOOTER ---
st.markdown("---")
st.markdown("<center>Projet 1 Blockchain - Système de Registre Certifié 2026</center>", unsafe_allow_html=True)