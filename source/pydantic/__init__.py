__version__ = "2.12.0"

class BaseModel:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
    def model_dump(self):
        return dict(self.__dict__)
    def dict(self):
        return dict(self.__dict__)

class ConfigDict(dict):
    pass

class TypeAdapter:
    def __init__(self, type_):
        self.type_ = type_
    def validate_python(self, value):
        return value
    def dump_python(self, value):
        return value

def create_model(name, **fields):
    return type(name, (BaseModel,), {k: None for k in fields})

def Field(default=None, **kwargs):
    return default
