'''
pySoketClient: Listen for socket method events and run analytics on machines
'''

import json
import time
import subprocess
import socketio
from v3code.confige import main as C
from v3code import private_data as P

print(P.USERNAME)
# static configs
# test env
USERNAME = P.USERNAME
PASSWORD = P.PASSWORD
HOST = P.HOST

# live env
# USERNAME = P.USERNAME
# PASSWORD = P.PASSWORD
# HOST = P.HOST

runningMachineTime = {}
runningMachineNewEntry = {}

def consoleLog(*msg,fId='',mId=''):
    '''Print log only if debug is true'''
    print(f'[+info] {mId}', end=' ')
    for i in msg:
        print(i, end=' ')
    print()
    print()
    with open(f"lsocket_log.txt/{fId}" ,'a', encoding='utf-8') as f:
        line = '\n[+info] '
        for i in msg:
            line =line + str(i)+' '
        line=line+ ' \n'

        f.write(line)


# Socket functions
def connectSocket():
    ''' make connection with socket io '''
    try:
        sio = socketio.Client({"request_timeout":60})
        # sio.connect(f'https://nyttdev.com:3006?application=python')
        sio.connect('https://nyttdev.com:3006?application=python', transports='polling')
        consoleLog('socket connected', sio.sid)
        return sio
    except Exception as e:
        consoleLog('error while connecting socket ', e)

def disConnectSocket(socket1):
    ''' disconnect from socket and sleep for 1 second to make sure every process complete before disconnect'''
    try:
        time.sleep(1)
        consoleLog('socket disconnecting', socket1.sid)
        socket1.disconnect()
        consoleLog('socket after disconnect', socket1.sid)
    except Exception as e:
        consoleLog('error while disconnecting socket ', e)

def soocketCallBack(*ags, **kwags):
    ''' call back function for socket'''
    consoleLog('data sent msg from call back', ags, kwags)

def emittMethod(socket1, method, data):
    '''emit method with given data'''
    try:
        data = json.dumps(data)
        socket1.emit(method,data = data,callback=soocketCallBack )
        consoleLog(method, 'emitted')
    except Exception as e:
        consoleLog('error while emmiting method ', e, data)


def checkAfter90sec(factoryId, machineId):
    '''check after 90 sec, if there any othere requst for a machine, run script again, Not in use '''
    time.sleep(92)
    keyData= f'{factoryId}_{machineId}'
    if keyData in runningMachineNewEntry:
        if runningMachineNewEntry[keyData]:
            runningMachineNewEntry[keyData] = False
            consoleLog('running analytics after 90 sec ',factoryId, machineId )
            runAnalyticsForOneMachine(factoryId, machineId)



def runAnalyticsForOneMachine(factoryId, machineId):
    ''' run analytics for a machine'''
    time.sleep(1) #wait for 3 second before starting process
    machineId = str(machineId)
    keyData= f'{factoryId}_{machineId}'

    isToprocess = True
    if keyData in runningMachineTime:
        if time.time()-runningMachineTime[keyData] <90:
            # runningMachineNewEntry[keyData] = True
            consoleLog('we have just processed this machine 90sec ago we will not process it again',keyData,runningMachineTime[keyData],time.time(), 'diffrence is ', time.time()-runningMachineTime[keyData] )
            isToprocess = False

    if isToprocess:
        runningMachineTime[keyData] = time.time()
        factoryName = [i for i in C.source_data if i['dbName'] == f'r_nytt_factory{factoryId}' and i['dbIp']==HOST and i['dbuser']==USERNAME and i['dbPassword']==PASSWORD][0]['logName']
        print('run analytics for factory and machine',machineId, factoryName)
        command = subprocess.Popen([P.PYTHON_ENV, 'runAnalytics.py', '-f', factoryName,'-m',machineId])
        consoleLog(f'process id {command.pid}')
        # checkAfter90sec( factoryId, machineId)


def main():
    '''Main function'''
    socketMain = connectSocket()


    @socketMain.on('Disconnect MTConnect')
    def runAnalyticsOnMtconnectdisconnect(*data):
        print(data)
        machineId = data[1]
        factoryId = data[2]
        consoleLog(f'event Disconnect MTConnect data : {data}, machineId:{machineId} factoryId {factoryId}')
        runAnalyticsForOneMachine(factoryId, machineId)


    @socketMain.event
    def connect():
        print('connection established')

    @socketMain.event
    def beta_color_upadate(data):
        # 11:37:24:904 {"accuracy":"0.00","color":"NoDataStacklight",
        # "currentTime":"1655964441","duration":"0","factoryId":"5",
        # "machineId":"497","isOnline":"1","originalTime":"1655964441",
        # "userId":"0","durationLogId":0,"redStatus":"0","yellowStatus":"0",
        # "greenStatus":"0","whiteStatus":"0","blueStatus":"0","nodatastacklightStatus":"1",
        # "logId":6370531,"stateVal":"Running","machineStatus":"0"}
        machineId = data['machineId']
        factoryId = data['factoryId']
        consoleLog(f'event beta_color_upadate data : {data}')
        runAnalyticsForOneMachine(factoryId, machineId)

    @socketMain.event
    def mt_connect_log_response(data):
    # {"ControllerMode":"MTConnect 1","Partcount":"1","PathFeedrate":"0",
    # "PathPosition":"0","RotatoryActVelo":"0","RotatoryLoad":"0",
    # "RotatoryOverrideVelo":"0","State":"ACTIVE","Xload":"0",
    # "Yload":"0","Zload":"0","emergencystop":"SPLASH GUARD, DOOR OPENED / OPERATOR'S DOOR OPENED",
    # "factoryId":"5","line":"M53","machineId":"473","originalTime":1655967082491,
    # "toolid":"151","stateVal":"Running"}
        machineId = data['machineId']
        factoryId = data['factoryId']
        consoleLog(f'event mt_connect_log_response data : {data}')
        runAnalyticsForOneMachine(factoryId, machineId)

    @socketMain.event
    def virtual_machine_log_response(data):
        #  {"IOName":"GPIO15","factoryId":"5","originalTime":"2022-06-23 08:54:15","signal":"0","machineId":480}
        machineId = data['machineId']
        factoryId = data['factoryId']
        consoleLog(f'event virtual_machine_log_response data : {data}')
        runAnalyticsForOneMachine(factoryId, machineId)


    @socketMain.event
    def remove_machine_parts_in_order_response(data):
        consoleLog(f'event remove_machine_parts_in_order_response data : {data}')
        # print('Received data: ', data)
        machineId = data['machineId']
        factoryId = data['factoryId']
        # print('machineId: ', machineId)
        # print('factoryId: ', factoryId)
        factoryName = [i for i in C.source_data if i['dbName'] == f'r_nytt_factory{factoryId}' and i['dbIp']==HOST and i['dbuser']==USERNAME and i['dbPassword']==PASSWORD][0]['logName']
        # print(factoryName)
        command1 = subprocess.Popen([P.PYTHON_ENV, 'readData.py', '-f', factoryName])
        _, _ = command1.communicate() #  this will make the script wait for the complete command
        subprocess.Popen([P.PYTHON_ENV, 'runAnalyticsForOneFactory.py', '-d', f'r_nytt_factory{factoryId}', '-m',f'{machineId}' ], cwd=r'partAnalyitcs_test/')

    return socketMain


try:
    socket = main()
    print("waiting..")
    socket.wait()
except KeyboardInterrupt as error:
    #sio.emit('asr', {"command":"disconnect"})

    socket.disconnect()
    print(f"sio.connected:{socket.connected}" )

print("end")
