import os
import sys

# Ensure any files imported from src (ie src/hem.py) can see their local imports
this_dir = os.path.dirname(__file__)
proj_path = os.path.dirname(this_dir)
src_path = os.path.join(proj_path, 'src')
sys.path.append(os.path.abspath(src_path))