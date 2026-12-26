# Power BI pack

No `.pbix` file is claimed. This folder provides a buildable Power BI semantic-model pack:

1. Run `python examples/export_powerbi.py`.
2. Import CSVs from `sample_data/powerbi/` into Power BI Desktop.
3. Create relationships in `data_model.md`.
4. Add measures from `dax_measures.dax` (30+ measures).
5. Apply `theme.json`.
6. Build the six pages in `dashboard_blueprint.md`.

The bundled half-hourly data are synthetic. Real API samples are separate under `sample_data/real_api/`.
