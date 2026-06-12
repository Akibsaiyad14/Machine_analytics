'''
runCron: is first entry point for analytics process,
        it runs process on all factory in parallal
'''

try:
    from v3code.confige import main as C
    from v3code.private_data import PYTHON_ENV
    import subprocess
except ImportError as e:
    print('Error while importing module', e)

# Get factory names to process
factoryNames= C.analyticRunOn
# factoryNames = ['tvm_local']
FactoryInCommand = []


#process each factory
for factory in factoryNames:
    # process only live env data
    if C.source_credentials[factory]['dbIp'] == C.THISSCRIPTFORIP:
        FactoryInCommand.append(factory)
        command = subprocess.Popen([PYTHON_ENV, 'runAnalytics.py', '-f', factory])
