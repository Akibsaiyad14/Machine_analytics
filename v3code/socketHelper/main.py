"""
Module Docstring:

This module defines functions for connecting to and disconnecting from a Socket.IO server, handling socket callbacks,
and emitting methods with data to the server.

Functions:
- connectSocket()
    Make a connection with the Socket.IO server.
    Returns:
    SocketIO Client object: Socket.IO client object for the established connection.
    This function attempts to connect to the Socket.IO server using the specified configuration.
    If successful, it logs the connection information. If an error occurs, it logs the error.

- disConnectSocket(socket)
    Disconnect from the Socket.IO server and sleep for 1 second.
    Parameters:
    - socket: SocketIO Client object to be disconnected.
    Returns:
    None
    This function disconnects from the Socket.IO server, sleeps for 1 second to ensure
    that all processes complete before disconnecting, and logs relevant information.
    If an error occurs during disconnection, it logs the error.

- soocketCallBack(*ags, **kwags)
    Callback function for handling data sent from the socket.
    Parameters:
    - *ags: Variable number of positional arguments.
    - **kwags: Variable number of keyword arguments.
    Returns:
    None
    This function logs information about the data received from the socket.

- emittMethod(socket, method, data)
    Emit a method with given data to the Socket.IO server.
    Parameters:
    - socket: SocketIO Client object.
    - method (str): Method to be emitted.
    - data: Data to be sent with the method.
    Returns:
    None
    This function converts the data to JSON format, emits the specified method with the data
    to the Socket.IO server, and logs relevant information. If an error occurs during emission,
    it logs the error.

"""

import time
import json
import socketio
from v3code import functions as F


def connectSocket():
    """
    Make a connection with the Socket.IO server.

    Returns:
    SocketIO Client object: Socket.IO client object for the established connection.

    This function attempts to connect to the Socket.IO server using the specified configuration.
    If successful, it logs the connection information. If an error occurs, it logs the error.

    """
    try:
        F.consoleLog('connecting socket',fm='main', level='Info')
        sio = socketio.Client({"request_timeout":60})
        print('sio   ', sio)
        # sio.connect(f'https://nyttdev.com:3006?application=python')
        sio.connect('https://nyttdev.com:3006?application=python', transports='polling')
        F.consoleLog('socket connected', sio.sid,fm='main', level= 'Info')
        # changed to polling after 6-jun-2022 websocket was not working
        return sio
    except Exception as e:
        F.consoleLog('error while connecting socket ', e,err=True,fm='main', level= 'Error')



def disConnectSocket(socket):
    """
    Disconnect from the Socket.IO server and sleep for 1 second.

    Parameters:
    - socket: SocketIO Client object to be disconnected.

    Returns:
    None

    This function disconnects from the Socket.IO server, sleeps for 1 second to ensure
    that all processes complete before disconnecting, and logs relevant information.
    If an error occurs during disconnection, it logs the error.

    """
    try:
        time.sleep(1)
        F.consoleLog('socket disconnecting', socket.sid,fm='main', level= 'Info')
        socket.disconnect()
        F.consoleLog('socket after disconnect', socket.sid,fm='main', level= 'Info')
    except Exception as e:
        F.consoleLog('error while disconnecting socket ', e,err=True,fm='main', level= 'Error')

def soocketCallBack(*ags, **kwags):
    """
    Callback function for handling data sent from the socket.

    Parameters:
    - *ags: Variable number of positional arguments.
    - **kwags: Variable number of keyword arguments.

    Returns:
    None

    This function logs information about the data received from the socket.

    """
    F.consoleLog('data sent msg from call back', ags, kwags,fm='main', level= 'Info')

def emittMethod(socket, method, data):
    """
    Emit a method with given data to the Socket.IO server.

    Parameters:
    - socket: SocketIO Client object.
    - method (str): Method to be emitted.
    - data: Data to be sent with the method.

    Returns:
    None

    This function converts the data to JSON format, emits the specified method with the data
    to the Socket.IO server, and logs relevant information. If an error occurs during emission,
    it logs the error.

    """
    try:
        data = json.dumps(data)
        socket.emit(method,data = data,callback=soocketCallBack )
        F.consoleLog(method, 'emitted',fm='main', level= 'Info')
    except Exception as e:
        F.consoleLog('error while emmiting method ', e, data,fm='main', level= 'Error')
