
# import socketio
# import json
# import time

# def gotData(*ags, **kwags):
#     print('data sent msg from call back', ags, kwags)

# sio = socketio.Client({"request_timeout":60})

# @sio.event
# def connect(*ags, **kwags):
#     print("socket connected!",time.time(), ags,kwags )
#     time.sleep(1)
#     data = {"factoryId": "5","machineId":"9", "type":"analytics","status":"1"}
#     sio.emit('Analytics status',data = data , callback=gotData)
#     time.sleep(1)
#     print('sent data by id', sio.sid)
#     sio.disconnect()

# @sio.event
# def disconnect():
#     print('disconnected from server')


# try:
#     sio.connect(f'https://nyttdev.com:3006?application=python')
#     sio.wait()
# except Exception as e:
#     print(e)
# finally:
#     print('end')



import socketio
import time
import json

def connectSocket():
    try:
        sio = socketio.Client({"request_timeout":60})
        sio.connect(f'https://nyttdev.com:3006?application=python',transports='websocket')
        return sio
    except Exception as e:
        print('error while connecting socket ', e)

def disConnectSocket(socket):
    try:
        time.sleep(1)
        socket.disconnect()
    except Exception as e:
        print('error while disconnecting socket ', e)

def soocketCallBack(*ags, **kwags):
    print('data sent msg from call back', ags, kwags)

def emittMethod(socket, method, data):
    try:
        data = json.dumps(data)
        socket.emit(method,data = data,callback=soocketCallBack )
    except Exception as e:
        print('error while emmiting method ', e)
        
socket = connectSocket()

startTime = time.time() #To track execution time of script

# datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

emittMethod(socket,'Analytics status',{"factoryId": 5,"machineId":9, "type":"analytics","status":0} )
disConnectSocket(socket)