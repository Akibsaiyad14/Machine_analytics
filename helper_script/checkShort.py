
import pandas as pd
from sqlalchemy import create_engine, engine, inspect
# from sqlalchemy import MetaData
import sqlalchemy
from datetime import datetime
import datetime as dt
import time
import numpy as np
import os
import itertools as it
import ast
import re
import traceback
from dateutil.parser import parse
import psutil
import math
import calendar
import config as C



def makeConnection(username, password, host, port=3306, database=''):
    '''make connection with data base'''
    port = str(port)
    engine = create_engine('mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database}'.format(database=database, host=host, username=username, password=password, port=port), echo=False)
    return engine

def consoleLog(*msg):
    '''Print log only if debug is true'''

    print('[+info] ', end=' ')
    for i in msg:
        print(i, end=' ')
    print()
    print()


def readTableFromDb(engine, tableName=None, queryString=None):
    ''' Read Table in database and return pandas dataframe '''
    try:
        if queryString:
            # consoleLog('Reading '+queryString)
            with engine.connect() as con:
                table = pd.read_sql(queryString, con)
                return table

        if tableName:
            # consoleLog('Reading '+tableName)
            table = pd.read_sql_table(tableName, engine)
            return table
    except Exception as e:
        print(e)
        return 'notExists'

    return None



def getCleanTable( machineId, engine):
    betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE originalTime like '2021-11-12 01:%' and  machineId=25 ORDER BY `betaDetectionLog`.`originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    consoleLog(betalogQury)
    betaLog = readTableFromDb(engine, queryString=betalogQury)

    betaLog[C.lightStatus] = np.where( betaLog[C.lightStatus].isin(C.nodataReson), C.valueInBetalog,betaLog[C.lightStatus] )
    




    betaLog = betaLog.sort_values([ C.idLog], ascending=[ False])
    betaLog[C.timeOriginal] = pd.to_datetime(betaLog[C.timeOriginal])
    betaLog = betaLog.sort_values([C.timeOriginal, C.idLog], ascending=[True, True])
    # betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)
    
    # remove entry with same original time
    betaLog = betaLog.sort_values([C.timeOriginal], ascending=[True])
    betaLog['nOriginalTimeTemp'] = pd.to_datetime(betaLog[C.timeOriginal].shift(-1)) #changed -1 to +1 to use lover logid insted of max log id 

    betaLog['removeThis'] = np.where(((betaLog['nOriginalTimeTemp']==betaLog[C.timeOriginal])), 1, 0)
    # consoleLog(betaLog)
    betaLog = betaLog[betaLog['removeThis']==0]
    betaLog.drop(['removeThis','nOriginalTimeTemp'], axis=1, inplace=True)
    consoleLog(betaLog)


engineSource = makeConnection('user', 'password', 'ip', port=3306, database = 'r_nytt_factory5')
getCleanTable(25, engineSource)
engineSource.dispose()