
import socketio
import time



def gotData(*ags, **kwags):
    print('data sent msg from call back', ags, kwags)

sio = socketio.Client({"request_timeout":60})
print('1')
@sio.event
def connect(*ags, **kwags):
    print("socket connect!",time.time(), ags,kwags )
    time.sleep(3)
    # data = json.dumps({"testing": "sending data"})
    data = {"testing": "sending data"}
    sio.emit('graphAnalyticsProcessing',data = data , callback=gotData)
    time.sleep(3)
    print('sent data by id', sio.sid)
    sio.disconnect()



@sio.on('graphAnalyticsProcessing')
def on_message(data):
    print('I received a message!', data)



@sio.on('screen_share_update_request')
def onn_message(*ags):
    print('________________________')
    print(ags[0])


@sio.event
def disconnect():
    print('disconnected from server')
print('2')
try:
    sio.connect('https://nyttdev.com:3006?application=python')
    sio.wait()
except Exception as e:
    print(e)
finally:
    print('end')
    