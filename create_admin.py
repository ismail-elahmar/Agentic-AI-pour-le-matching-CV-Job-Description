
import getpass

from database import init_db, create_user, get_user_by_email
from auth.security import hash_password


def main():
    init_db()

    print("=== Création d'un administrateur TalentBridge ===")

    name = input("Nom complet : ").strip()
    email = input("Adresse e-mail : ").strip().lower()
    password = getpass.getpass("Mot de passe (8 caractères minimum) : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")

    if len(name) < 2:
        print("Nom invalide.")
        return

    if len(password) < 8 or len(password.encode("utf-8")) > 72:
        print("Le mot de passe doit contenir entre 8 et 72 octets.")
        return

    if password != confirmation:
        print("Les mots de passe ne correspondent pas.")
        return

    if get_user_by_email(email):
        print("Un compte existe déjà avec cette adresse.")
        return

    user_id = create_user(
        full_name=name,
        email=email,
        password_hash=hash_password(password),
        role="admin"
    )

    print(f"Administrateur créé avec succès. ID : {user_id}")


if __name__ == "__main__":
    main()
