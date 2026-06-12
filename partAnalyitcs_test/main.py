''' main function'''

import time
import json
import subprocess
import pandas as pd
from sqlalchemy import create_engine, inspect
import config as C
import functions as F


def makeConnection(username, password, host, port=3306, database1=''):
    '''make connection with data base'''
    port = str(port)
    engine = create_engine(f'mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database1}')
    return engine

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
    except ValueError as e:
        print(e)
        return 'notExist'
    return None

def updateConfigJson():
    'update config.json as confugration in database'

    engine = makeConnection(C.USERNAME, C.PASSWORD, C.HOST, port=3306, database1 = '')
    insp = inspect(engine)
    dbList1 = insp.get_schema_names()
    engine.dispose()

    if C.MAINDATABASE  in dbList1:
        engine = makeConnection(C.USERNAME, C.PASSWORD, C.HOST, port=3306, database1 = C.MAINDATABASE)
    else:
        print("no db name ", C.MAINDATABASE)

    analyticsConfig = readTableFromDb(engine, tableName= C.CONFIGTABLE )
    analyticsConfig = dict(zip(analyticsConfig['Parameter'], analyticsConfig['Value']))
    engine.dispose()

    with open('config.json', 'w', encoding= 'utf-8') as jsonFile:
        json.dump(analyticsConfig, jsonFile,indent = 4)

    return analyticsConfig





startTime = time.time() #To track execution time of the script

print("- - -"*10)
analyticsConfig1 = updateConfigJson()

dbList = analyticsConfig1['runOn'].split(',')
dbList = [i.strip() for i in dbList] #remove space in factory name
# dbList = ['r_nytt_factory5']
for database in dbList:

    command = subprocess.Popen(['python', 'runAnalyticsForOneFactory.py', '-d', database])
    # out, err = command.communicate() #  this will make the script wait for the complete command
    # print("oneFactory out", out)
    # print('oneFactory err', err)

F.consoleLog(f"Process finished ---  seconds ---  {time.time()} - {startTime}" ,db=database)
