class BasicCatalog:
    @staticmethod
    def get_config(version: str) -> dict:
        return {
            "version": version,
            "catalog_name": "basic_catalog"
        }
