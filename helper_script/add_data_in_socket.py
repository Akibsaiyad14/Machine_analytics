import socketio
import json
import time
import datetime
import pytz

def consoleLog(*msg):
    '''Print log only if debug is true'''
    print('[+info] ', end=' ')
    for i in msg:
        print(i, end=' ')
    print()
    print()


# Socket functions
def connectSocket():
    ''' make connection with socket io '''
    try:
        consoleLog('connecting socket')
        sio = socketio.Client({"request_timeout":60})
        # sio.connect(f'https://nyttdev.com:3006?application=python')
        sio.connect(f'https://nyttdev.com:3006')
        return sio
    except Exception as e:
        consoleLog('error while connecting socket ', e)

def disConnectSocket(socket):
    ''' disconnect from socket and sleep for 1 second to make sure every process complete before disconnect'''
    try:
        time.sleep(1)
        socket.disconnect()
    except Exception as e:
        consoleLog('error while disconnecting socket ', e)

def soocketCallBack(*ags, **kwags):
    ''' call back function for socket'''
    consoleLog('data sent msg from call back', ags, kwags)

def emittMethod(socket, method, data):
    '''emit method with given data'''
    try:
        # data = json.dumps(data)
        socket.emit(method,data = data )
        consoleLog(method, 'emitted',data)
    except Exception as e:
        consoleLog('error while emmiting method ', e, data)

tz = pytz.timezone('Europe/Stockholm')
procTime = datetime.datetime.now(tz)
procTime = procTime.replace(tzinfo=None)
procTime = procTime.strftime('%Y-%m-%d %H:%M:%S')

machineName= 'IN DEV PYTHON ( IO )1'

socket = connectSocket()
# emittMethod(socket, 'AddMTConnectLog', data={"factoryId":"5","machineId":"775","State":"ACTIVE","ControllerMode":"IN DEV PYTHON ( MTConnect)","RotatoryLoad":"0","PathFeedrate":"0","PathPosition":"0","RotatoryActVelo":"0","RotatoryOverrideVelo":"0","Xload":"0","Yload":"0","Zload":"0","Partcount":1,"emergencystop":" SPLASH GUARD, DOOR OPENED / OPERATORS DOOR OPENED","toolid":"151","line":"M53","originalTime":int(time.time()*1000)})
emittMethod(socket, 'AddVirtualMachineLog', data={"IOName":f"{machineName}","signal":0,"factoryId":"5","originalTime":procTime})
time.sleep(1)
socket.disconnect()