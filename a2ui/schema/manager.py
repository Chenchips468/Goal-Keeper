from typing import List, Dict, Any

class A2uiValidator:
    def validate(self, layout: Dict[str, Any]) -> None:
        """Enforces schema structure of A2UI v0.9."""
        if not isinstance(layout, dict):
            raise ValueError("Layout must be a dictionary.")
        if layout.get("version") != "0.9":
            raise ValueError("Unsupported A2UI version. Expected '0.9'.")
        
        update_components = layout.get("updateComponents")
        if not update_components:
            raise ValueError("Missing 'updateComponents' field.")
        
        if "surfaceId" not in update_components:
            raise ValueError("Missing 'surfaceId' in 'updateComponents'.")
        
        components = update_components.get("components")
        if not isinstance(components, list):
            raise ValueError("'components' in 'updateComponents' must be a list.")
            
        for component in components:
            if not isinstance(component, dict):
                raise ValueError("Each component must be a dictionary.")
            if "id" not in component:
                raise ValueError("Each component must have an 'id'.")
            if "component" not in component:
                raise ValueError(f"Component '{component.get('id', 'unknown')}' must specify a 'component' type.")

class SelectedCatalog:
    def __init__(self):
        self.validator = A2uiValidator()

class A2uiSchemaManager:
    def __init__(self, version: str, catalogs: List[Dict[str, Any]]):
        self.version = version
        self.catalogs = catalogs

    def get_selected_catalog(self) -> SelectedCatalog:
        return SelectedCatalog()
