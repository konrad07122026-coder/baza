from datetime import datetime
import streamlit as st

from magazyn import generuj_towary, niski_stan, podsumowanie_magazynu, przyjecie, wydanie

st.set_page_config(page_title="Magazyn — Etap 1 (usprawniony)", layout="wide")

st.title("Magazyn — Etap 1 (pamięć aplikacji)")
st.caption("Dane utrzymywane wyłącznie w pamięci sesji (bez zapisu do pliku i bez bazy danych).")

# Inicjalizacja stanu sesji tylko raz na sesję użytkownika
if "seed" not in st.session_state:
    st.session_state["seed"] = 42

if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=st.session_state["seed"])

if "historia" not in st.session_state:
    st.session_state["historia"] = []

if "ostatni_komunikat" not in st.session_state:
    st.session_state["ostatni_komunikat"] = None


def _dodaj_wpis_historii(operacja: str, nazwa: str, ilosc: int, stan_po: int) -> None:
    """Dodaje wpis o wykonanej operacji na początek listy historii w sesji."""
    czas = datetime.now().strftime("%H:%M:%S")
    znak = "+" if operacja == "Przyjęcie" else "-"
    st.session_state["historia"].insert(
        0,
        {
            "czas": czas,
            "operacja": operacja,
            "towar": nazwa,
            "zmiana": f"{znak}{ilosc}",
            "stan_po": stan_po,
        },
    )


# Panel boczny: próg niskiego stanu, ziarno generowania i reset sesji
with st.sidebar:
    st.header("Ustawienia sesji")
    prog_niski = st.slider("Próg niskiego stanu", min_value=0, max_value=30, value=5, step=1)
    nowy_seed = int(st.number_input("Seed danych początkowych", min_value=0, step=1, value=st.session_state["seed"]))

    if st.button("Resetuj stan początkowy", use_container_width=True):
        st.session_state["seed"] = nowy_seed
        st.session_state["towary"] = generuj_towary(seed=nowy_seed)
        st.session_state["historia"] = []
        st.session_state["ostatni_komunikat"] = f"Zresetowano magazyn (seed={nowy_seed})."
        st.rerun()

# Metryki podsumowujące stan magazynu
stats = podsumowanie_magazynu(st.session_state["towary"], prog=prog_niski)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Liczba towarów", stats["liczba_pozycji"])
m2.metric("Łącznie sztuk", stats["suma_sztuk"])
m3.metric(f"Niski stan (<= {prog_niski})", stats["pozycje_niski_stan"])
m4.metric("Stan zerowy (0 szt.)", stats["pozycje_zero"])

df_aktualny = st.session_state["towary"]
lista_towarow = df_aktualny["nazwa"].tolist()

# Formularz przyjęć i wydań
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
            nazwa_czystsza = towar.strip()
            if operacja == "Przyjęcie":
                nowy_stan = przyjecie(st.session_state["towary"], nazwa_czystsza, ilosc)
            else:
                nowy_stan = wydanie(st.session_state["towary"], nazwa_czystsza, ilosc)

            stan_po_operacji = int(
                nowy_stan.loc[nowy_stan["nazwa"] == nazwa_czystsza, "liczba"].iloc[0]
            )
            st.session_state["towary"] = nowy_stan
            _dodaj_wpis_historii(operacja, nazwa_czystsza, ilosc, stan_po_operacji)
            st.session_state["ostatni_komunikat"] = (
                f"{operacja}: {nazwa_czystsza} ({'+' if operacja == 'Przyjęcie' else '-'}{ilosc} szt.) -> stan: {stan_po_operacji}."
            )
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

if st.session_state["ostatni_komunikat"]:
    st.success(st.session_state["ostatni_komunikat"])

# Tabela główna z wyszukiwaniem i filtrem niskiego stanu
st.subheader("Aktualny stan magazynu")
col_szukaj, col_filtr = st.columns([3, 1])
with col_szukaj:
    fraza = st.text_input("Szukaj towaru po nazwie", placeholder="Wpisz fragment nazwy...")
with col_filtr:
    tylko_niski = st.checkbox(f"Tylko stan <= {prog_niski}", value=False)

df_widok = niski_stan(df_aktualny, prog=prog_niski) if tylko_niski else df_aktualny.copy()
if fraza.strip():
    maska_nazwy = df_widok["nazwa"].str.contains(fraza.strip(), case=False, na=False)
    df_widok = df_widok.loc[maska_nazwy].reset_index(drop=True)

st.dataframe(df_widok, use_container_width=True, hide_index=True)

# Historia operacji w sesji
st.subheader("Historia operacji w tej sesji")
if st.session_state["historia"]:
    st.dataframe(st.session_state["historia"], use_container_width=True, hide_index=True)
    if st.button("Wyczyść historię"):
        st.session_state["historia"] = []
        st.rerun()
else:
    st.info("Brak zarejestrowanych operacji w bieżącej sesji.")
