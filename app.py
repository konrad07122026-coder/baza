import streamlit as st

from magazyn import generuj_towary, niski_stan, przyjecie, wydanie

st.set_page_config(page_title="Magazyn — Etap 1", layout="centered")

st.title("Magazyn — Etap 1 (pamięć aplikacji)")
st.caption("Dane utrzymywane wyłącznie w pamięci sesji (bez zapisu do pliku i bez bazy danych).")

# Generowanie danych tylko raz na aktywną sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "ostatni_komunikat" not in st.session_state:
    st.session_state["ostatni_komunikat"] = None

df_aktualny = st.session_state["towary"]
lista_towarow = df_aktualny["nazwa"].tolist()

with st.form("formularz_operacji"):
    tryb_wpisu = st.radio(
        "Wybór towaru",
        options=["Istniejący towar", "Nowy towar (przyjęcie)"],
        horizontal=True,
    )

    if tryb_wpisu == "Istniejący towar" and lista_towarow:
        towar = st.selectbox("Towar", options=lista_towarow)
    else:
        towar = st.text_input("Towar", placeholder="np. Pasek spinający PP")

    ilosc = int(st.number_input("Ilość", min_value=1, step=1, value=1))
    operacja = st.selectbox("Operacja", options=["Przyjęcie", "Wydanie"])

    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    if operacja == "Wydanie" and tryb_wpisu != "Istniejący towar":
        st.error("Wydanie można wykonać wyłącznie dla istniejącego towaru.")
    else:
        try:
            if operacja == "Przyjęcie":
                nowy_stan = przyjecie(st.session_state["towary"], towar, ilosc)
                st.session_state["towary"] = nowy_stan
                st.session_state["ostatni_komunikat"] = f"Przyjęto {ilosc} szt. towaru: {towar.strip()}."
            else:
                nowy_stan = wydanie(st.session_state["towary"], towar, ilosc)
                st.session_state["towary"] = nowy_stan
                st.session_state["ostatni_komunikat"] = f"Wydano {ilosc} szt. towaru: {towar.strip()}."
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

if st.session_state["ostatni_komunikat"]:
    st.success(st.session_state["ostatni_komunikat"])

st.subheader("Aktualny stan magazynu")
st.dataframe(st.session_state["towary"], use_container_width=True, hide_index=True)

st.subheader("Towary na niskim stanie (próg <= 5)")
prog_niski = st.slider("Próg niskiego stanu", min_value=0, max_value=30, value=5, step=1)
df_niski = niski_stan(st.session_state["towary"], prog=prog_niski)
st.dataframe(df_niski, use_container_width=True, hide_index=True)
