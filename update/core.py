"""Start the existing supervisor with the signed Core tree and the existing venv."""
from deployment import autonomous as supervisor

original=supervisor.child_command
supervisor.BASE=supervisor.Path('/opt/adega-update/runtime/current/core')
def command(mode,key):
    argv=original(mode,key)
    argv[0]=supervisor.sys.executable
    return [argv[0],'-B',*argv[1:]]
supervisor.child_command=command
raise SystemExit(supervisor.main())
