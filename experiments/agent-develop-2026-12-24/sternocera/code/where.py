"""Where things lie. The master is chosen by the environment: MASTER=ring python grade.py ..."""
import os
W = 'G:/strehl-work/agent-develop-sternocera/'
D = W + 'm/' + os.environ.get('MASTER', 'ring') + '/'
