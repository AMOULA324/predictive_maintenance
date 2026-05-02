import os
import sys

# Ajouter le backend au path
sys.path.insert(0, os.path.abspath("c:/Users/pc/Downloads/projet_ocp_v4_final/projet_ocp/backend"))

from fastapi.testclient import TestClient
from main import app

def run_tests():
    print("Demarrage du client de test FastAPI...")
    with TestClient(app) as client:
        print("\n--- Test GET / ---")
        response = client.get("/")
        print("Status:", response.status_code)
        print("Response:", response.json())
        
        print("\n--- Test GET /api/prediction/status ---")
        response = client.get("/api/prediction/status")
        print("Status:", response.status_code)
        print("Response:", response.json())
        
        if response.status_code == 200 and response.json().get("model_available"):
            print("\n[SUCCES] Le modele a ete charge correctement !")
        else:
            print("\n[ERREUR] Le modele n'a pas pu etre charge.")

if __name__ == "__main__":
    run_tests()
