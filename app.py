from __future__ import annotations

import random
import pandas as pd

KOLUMNY = ["nazwa", "liczba"]

PRZYKLADOWE_TOWARY: list[tuple[str, int, int]] = [
    ("Paleta drewniana EUR", 15, 45),
    ("Folia stretch czarna", 8, 30),
    ("Karton klapowy 60x40x40", 20, 80),
    ("Taśma pakowa akrylowa", 12, 50),
    ("Etykieta logistyczna 100x150", 25, 100),
    ("Narożnik tekturowy ochronny", 10, 40),
    ("Zapasowa bateria do skanera", 2, 10),
]


def _pusty_magazyn() -> pd.DataFrame:
    """Tworzy pusty DataFrame o wymaganych kolumnach i typach danych."""
    return pd.DataFrame({"nazwa": pd.Series(dtype="str"), "liczba": pd.Series(dtype="int64")})


def _waliduj_df(df: pd.DataFrame) -> pd.DataFrame:
    """Zwraca bezpieczną kopię DataFrame i sprawdza poprawność struktury."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Parametr 'df' musi być obiektem pandas DataFrame.")
    if list(df.columns) != KOLUMNY:
        raise ValueError(f"DataFrame musi mieć kolumny {KOLUMNY}, a ma: {list(df.columns)}.")

    kopia = df.copy()
    kopia["nazwa"] = kopia["nazwa"].astype("str")
    kopia["liczba"] = kopia["liczba"].astype("int64")
    return kopia


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje powtarzalny stan początkowy magazynu dla zadanego ziarna losowości."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("Parametr 'seed' musi być liczbą całkowitą.")

    rng = random.Random(seed)
    wiersze: list[dict[str, str | int]] = []

    for nazwa, min_szt, max_szt in PRZYKLADOWE_TOWARY:
        liczba = rng.randint(min_szt, max_szt)
        wiersze.append({"nazwa": nazwa, "liczba": liczba})

    df = pd.DataFrame(wiersze, columns=KOLUMNY)
    df["nazwa"] = df["nazwa"].astype("str")
    df["liczba"] = df["liczba"].astype("int64")
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Dodaje n sztuk towaru do kopii DataFrame; dopisuje nowy towar przez pd.concat."""
    if not isinstance(nazwa, str) or not nazwa.strip():
        raise ValueError("Nazwa towaru nie może być pusta.")
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość przyjęcia musi być liczbą całkowitą większą od 0.")

    nazwa_czystsza = nazwa.strip()
    nowy_df = _waliduj_df(df)

    if nowy_df.empty:
        nowy_wiersz = pd.DataFrame([{"nazwa": nazwa_czystsza, "liczba": int(n)}], columns=KOLUMNY)
        nowy_wiersz["nazwa"] = nowy_wiersz["nazwa"].astype("str")
        nowy_wiersz["liczba"] = nowy_wiersz["liczba"].astype("int64")
        return nowy_wiersz

    maska = nowy_df["nazwa"] == nazwa_czystsza
    if maska.any():
        idx = nowy_df.index[maska][0]
        aktualna_liczba = int(nowy_df.loc[idx, "liczba"])
        nowy_df.loc[idx, "liczba"] = aktualna_liczba + int(n)
        return nowy_df

    nowy_wiersz = pd.DataFrame([{"nazwa": nazwa_czystsza, "liczba": int(n)}], columns=KOLUMNY)
    nowy_wiersz["nazwa"] = nowy_wiersz["nazwa"].astype("str")
    nowy_wiersz["liczba"] = nowy_wiersz["liczba"].astype("int64")
    return pd.concat([nowy_df, nowy_wiersz], ignore_index=True)


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Odejmuje n sztuk towaru na kopii DataFrame; zgłasza ValueError przy braku lub niedoborze."""
    if not isinstance(nazwa, str) or not nazwa.strip():
        raise ValueError("Nazwa towaru nie może być pusta.")
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość wydania musi być liczbą całkowitą większą od 0.")

    nazwa_czystsza = nazwa.strip()
    nowy_df = _waliduj_df(df)

    if nowy_df.empty:
        raise ValueError(f"Towar '{nazwa_czystsza}' nie istnieje w magazynie.")

    maska = nowy_df["nazwa"] == nazwa_czystsza
    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czystsza}' nie istnieje w magazynie.")

    idx = nowy_df.index[maska][0]
    stan_obecny = int(nowy_df.loc[idx, "liczba"])

    if n > stan_obecny:
        raise ValueError(
            f"Za mało towaru '{nazwa_czystsza}' na stanie: dostępnych {stan_obecny}, próba wydania {n}."
        )

    nowy_df.loc[idx, "liczba"] = stan_obecny - int(n)
    return nowy_df


def niski_stan(df: pd.DataFrame, prog: int = 5) -> pd.DataFrame:
    """Zwraca kopię wierszy, których stan magazynowy jest mniejszy lub równy progowi."""
    if isinstance(prog, bool) or not isinstance(prog, int) or prog < 0:
        raise ValueError("Próg stanu musi być liczbą całkowitą większą lub równą 0.")

    kopia = _waliduj_df(df)
    if kopia.empty:
        return _pusty_magazyn()

    wynik = kopia.loc[kopia["liczba"] <= int(prog)].copy()
    return wynik.reset_index(drop=True)


def podsumowanie_magazynu(df: pd.DataFrame, prog: int = 5) -> dict[str, int]:
    """Zwraca podstawowe statystyki magazynu (liczba pozycji, suma sztuk, niski stan)."""
    if isinstance(prog, bool) or not isinstance(prog, int) or prog < 0:
        raise ValueError("Próg stanu musi być liczbą całkowitą większą lub równą 0.")

    kopia = _waliduj_df(df)
    niskie = niski_stan(kopia, prog=prog)

    return {
        "liczba_pozycji": int(len(kopia)),
        "suma_sztuk": int(kopia["liczba"].sum()) if not kopia.empty else 0,
        "pozycje_niski_stan": int(len(niskie)),
        "pozycje_zero": int((kopia["liczba"] == 0).sum()) if not kopia.empty else 0,
    }
