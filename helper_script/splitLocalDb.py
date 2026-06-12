import sqlalchemy 
import pandas as pd
import time

def makeConnection(localDbPath):
    engine = sqlalchemy.create_engine(f'sqlite:///{localDbPath}')
    return engine

def runQuery(engine,  queryList = [], isLog=True):
    ''' run query in database'''
    # consoleLog(queryList)
    query =''
    try:
        with engine.connect() as con:
            for query in queryList:
                if isLog:
                    consoleLog(query)
                rs  = con.execute(query)
                # time.sleep(2)
                # for row in rs:
                #     print(row)
    except Exception as e:
        if isLog:
            consoleLog('Fail to run qury',query, e)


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
    except ValueError as e:
        print(type(e))
        print(e)
        return 'notExists'

    return None

def storeTableToDb(df, name, engine, primaryKey=None, query=None, ifExists='replace', indexBool=False, dType=None, chunksize=2000):
    ''' store pandas dataframe to database'''
    returnValue = False
    try:
        df.to_sql(name, engine, if_exists=ifExists, index=indexBool, chunksize=chunksize, dtype=dType)
        returnValue = True
    except Exception as e:
        consoleLog('Error while storing table to database ', name, e)

    with engine.connect() as con:
        try:
            if primaryKey:
                con.execute("ALTER TABLE `" + name + "` ADD PRIMARY KEY (`" + primaryKey + "`);")
        except Exception as e:
            consoleLog('PRIMARY KEY not added in table : ', name)
            # consoleLog(e)

        try:
            if query:
                for i in query:
                    con.execute(i)
        except Exception as e:
            consoleLog('Error while executing query in table ', name, e, query)
    return returnValue


localDbPath = '../Database/ip_r_nytt_factory5_DB.db'
localDb = makeConnection(localDbPath)

machine = readTableFromDb(localDb, tableName='machine')
machineIds = machine['machineId'].unique()
print(machine)
print(machineIds)

for machineId in machineIds:
    # if machineId ==11:
    localMachineDb = f'../Database/ip_r_nytt_factory5_{machineId}.db'
    localMachineDb = makeConnection(localMachineDb)



    prelimeCleanTable = readTableFromDb(localDb, tableName= f'{machineId}prelimCleanBetaDetectionLog')
    if type(prelimeCleanTable) != str:
        storeTableToDb(prelimeCleanTable,f'{machineId}prelimCleanBetaDetectionLog',localMachineDb )
    
    analyticsGraphData = readTableFromDb(localDb, tableName= f'{machineId}analyticsGraphData') 
    if type(analyticsGraphData) != str:
        storeTableToDb(analyticsGraphData,f'{machineId}analyticsGraphData',localMachineDb )

    prelimeBetaDetectionLog = readTableFromDb(localDb, tableName= f'{machineId}prelimeBetaDetectionLog') 
    if type(prelimeBetaDetectionLog) != str:
        storeTableToDb(prelimeBetaDetectionLog,f'{machineId}prelimeBetaDetectionLog',localMachineDb )

    partsLogAnalytics = readTableFromDb(localDb, tableName= f'partsLogAnalytics{machineId}') 
    if type(partsLogAnalytics) != str:
        storeTableToDb(partsLogAnalytics,f'partsLogAnalytics{machineId}',localMachineDb )

    SensorpartsLogAnalytics = readTableFromDb(localDb, tableName= f'SensorpartsLogAnalytics{machineId}') 
    if type(SensorpartsLogAnalytics) != str:
        storeTableToDb(SensorpartsLogAnalytics,f'SensorpartsLogAnalytics{machineId}',localMachineDb )


    processedBetalog = readTableFromDb(localDb, tableName= f'processedBetalog_{machineId}') 
    if type(processedBetalog) != str:
        storeTableToDb(processedBetalog,f'processedBetalog_{machineId}',localMachineDb )

    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `{machineId}prelimCleanBetaDetectionLog` '''])
    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `{machineId}analyticsGraphData` '''])
    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `{machineId}prelimeBetaDetectionLog` '''])
    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `partsLogAnalytics{machineId}` '''])
    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `SensorpartsLogAnalytics{machineId}` '''])
    # runQuery(localDb, [f'''DROP TABLE IF EXISTS `processedBetalog_{machineId}` '''])

localDb.dispose()