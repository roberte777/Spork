from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel


class MaintenanceSummary(SporkOutModel):
    data_dir_size: str
    cleanable_images: int
    cleanable_dirs: int


class MaintenanceStorageDetails(SporkModel):
    temp_dir_size: str
    backups_dir_size: str
    groups_dir_size: str
    recipes_dir_size: str
    user_dir_size: str
