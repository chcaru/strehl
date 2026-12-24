"""place.py: the one work folder of a master. SCARAB_WORK names another one, so that another master of the stack has its own."""
import os
D = os.environ.get('SCARAB_WORK', 'G:/strehl-work/agent-develop-scarab').replace('\\', '/').rstrip('/') + '/'
