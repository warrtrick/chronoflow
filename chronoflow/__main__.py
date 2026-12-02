import sys
from .db import Base, engine
from . import models
if __name__ == "__main__":
    if sys.argv[1:] == ["migrate"]: Base.metadata.create_all(engine()); print("schema created")
    else: print("use: python -m chronoflow migrate")
