# Hangdraadindeling

Streamlit-app voor de hangdraadindeling en hangdraadlengtes van B1-bovenleiding zonder Y-draden.

De app ondersteunt:

- een standaardveld met één net (rijdraad en draagkabel);
- velden 2 en 3 van een OSI over vier velden met een continu en gestippeld net;
- een analytische kettinglijn tussen ongelijke of gelijke steunpunthoogten;
- controle van maximaal 7,0 m hangdraadafstand en minimaal 0,5 m hangdraadlengte;
- interactieve langsprofielen en CSV-export.

De gebruikte uitgangspunten zijn ontleend aan ISV00026 en OVS00024-5.1. De berekening is een geometrisch hulpmiddel en geen vervanging voor een projectspecifiek bovenleidingontwerp.

## Lokaal starten

Installeer [uv](https://docs.astral.sh/uv/) en voer uit:

```shell
uv sync
uv run streamlit run streamlit_app.py
```

## Tests

```shell
uv run python -m unittest -v
```

De Streamlit Community Cloud-entrypoint is `streamlit_app.py`.
