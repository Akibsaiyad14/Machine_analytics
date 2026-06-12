""" Helper script for main function and all connection related functions are available"""
import time
from sqlalchemy import create_engine
import sqlalchemy
import pandas as pd
from v3code.confige.main import source_credentials, load_data
from v3code import functions as F
from v3code.confige import main as C




def connectSource(factory, database):
    """
    Connect to the source database for data extraction.

    This function establishes a connection to the source database specified by the given factory and database parameters.
    It logs the connection status and any errors that may occur during the connection.

    Parameters:
    - factory : Factory identifier for source database configuration.
    - database : Database name for the source database.

    Returns:
    - engineSource : engine representing the connection to the source database.

    If successful, the function returns an SQLAlchemy engine connected to the source database. The connection status is
    logged with informational details. If an error occurs during the connection, it is logged along with relevant details.
    """
    # source database
    F.consoleLog('connecting with source',fm='main', level='Info')
    username1 = source_credentials[factory]['dbuser']
    password1 = source_credentials[factory]['dbPassword']
    ip1 = source_credentials[factory]['dbIp']
    port1 = 3306
    database1 = database
    engineSource = makeConnection(username1, password1, ip1, database=database1, port=port1)
    return engineSource

def connectLoad(factory):
    """
    Connect to the load database for data storage.

    This function establishes a connection to the load database using the specified factory parameters.
    It logs the connection status and any errors that may occur during the connection.

    Parameters:
    - factory : Factory identifier for load database configuration.

    Returns:
    - engineLoad : engine representing the connection to the load database.

    If successful, the function returns an SQLAlchemy engine connected to the load database. The connection status is
    logged with informational details. If an error occurs during the connection, it is logged along with relevant details.
    """
    F.consoleLog('connectting with load',fm='main', level='Info')
    username2 = load_data[factory]['loadUserName']
    password2 = load_data[factory]['loadPassword']
    ip2 = load_data[factory]['loadHostName']
    port2 = load_data[factory]['loadPortNumber']
    database2 = load_data[factory]['loadDatabaseName']
    engineLoad = makeConnection(username2, password2, ip2, database=database2, port=port2)
    return engineLoad

def connectMainInLoad(factory):
    """
    Connect to the 'r_nytt_main' database within the load environment.

    This function establishes a connection to the 'r_nytt_main' database within the load environment
    using the specified factory parameters. It logs the connection status and any errors that may occur
    during the connection.

    Parameters:
    - factory : Factory identifier for load database configuration.

    Returns:
    - engineLoad : engine representing the connection to 'r_nytt_main'.

    If successful, the function returns an SQLAlchemy engine connected to the 'r_nytt_main' database in the load environment.
    The connection status is logged with informational details. If an error occurs during the connection, it is logged along
    with relevant details.
    """
    F.consoleLog('connectting with load',fm='main',level='Info')
    username3 = load_data[factory]['loadUserName']
    password3 = load_data[factory]['loadPassword']
    ip3 = load_data[factory]['loadHostName']
    port3 = load_data[factory]['loadPortNumber']
    database3 = 'r_nytt_main'
    engineLoad = makeConnection(username3, password3, ip3, database=database3, port=port3)
    return engineLoad

def makeConnection(username, password, host, port=3306, database=''):
    """
    Make a connection with the database using SQLAlchemy.

    Parameters:
    - username (str): Username for database authentication.
    - password : Password for database authentication.
    - host (str): Database host address.
    - port (int): Port number for the database connection (default is 3306).
    - database (str): Name of the database to connect to.

    Returns:
    SQLAlchemy engine object: Engine object for the established database connection.

    This function creates a connection to a MySQL database using the provided credentials.
    It returns an SQLAlchemy engine object for interacting with the database.

    """
    # from urllib.parse import quote
    # password = quote(password)

    port = str(port)
    engine = create_engine(f'mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database}')
    return engine

def runQuery(engine,  queryList = [], isLog=False):
    """
    Run queries in the specified database using the provided SQLAlchemy engine.

    This function executes a list of SQL queries in the specified database using the provided SQLAlchemy engine.
    It supports logging each query if required and logs any errors encountered during query execution.

    Parameters:
    - engine : engine representing the database connection.
    - queryList : List of SQL queries to be executed.
    - isLog : If True, print each query before execution.

    Returns:
    None

    If successful, the function executes each query in the database. If `isLog` is True, it prints each query before execution.
    If an error occurs during query execution, it is logged along with the relevant details.
    """

    query =''
    try:
        with engine.connect() as con:
            for query in queryList:
                if isLog:
                    print(query)
                con.execute(query)
    except Exception as e:
        if isLog:
            F.consoleLog('Fail to run qury',query, e, db=engine.url.database,err=True,fm='main',level='Error')

def readTableFromDb(engine, tableName=None, queryString=None,isToLogError = True):
    """
    Read a table from the database and return a pandas DataFrame.

    This function retrieves data from the database using either the provided table name or a custom SQL query string.
    The function returns a pandas DataFrame containing the queried data.

    Parameters:
    - engine : engine representing the database connection.
    - tableName (str): Name of the table to read. Use this parameter when reading a specific table.
    - queryString (str): Custom SQL query string. Use this parameter when a specific query is needed.

    Returns:
    - pandas.DataFrame: DataFrame containing the data from the specified table or query.

    If the provided table or query does not exist, the function returns the string 'notExist'.
    """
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
        if isToLogError:
            print(e)
        return 'notExist'
    return None

def storeTableToDb(df, name, engine, primaryKey=None, query=None, ifExists='replace', indexBool=False, dType=None, chunksize=2000, totalWaittime=3):
    """
    Store a pandas DataFrame to a database table.

    This function writes the contents of a pandas DataFrame to a specified table in the database.

    Parameters:
    - df (DataFrame): The DataFrame to be stored.
    - name (str): Name of the table in the database.
    - engine : engine representing the database connection.
    - primaryKey : Name of the primary key column. If provided, a primary key constraint will be added.
    - query : List of additional SQL queries to be executed after storing the DataFrame.
    - ifExists : Behavior when the table already exists. Options: 'fail', 'replace', 'append'.
    - indexBool : Whether to include the DataFrame's index as a column in the table.
    - dType : Dictionary specifying the datatype for columns when creating the table.
    - chunksize (int): Number of rows to write at a time.
    - totalWaittime : Maximum number of attempts to write the DataFrame to the database.

    Returns:
    - bool: True if the operation is successful, False otherwise.
    """
    returnValue = False
    attmept = 0
    while attmept <totalWaittime:
        try:
            df.to_sql(name, engine, if_exists=ifExists, index=indexBool, chunksize=chunksize, dtype=dType)
            returnValue = True
            if attmept!=0:
                F.consoleLog(f'store data finished after {attmept} attmept , {name}', db=engine.url.database,fm='main',level='Warning')
            attmept= totalWaittime+2
        except Exception as e:
            time.sleep(1)
            attmept = attmept+1
            F.consoleLog('Error while storing table to database ', name, e, 'attmept', attmept, db=engine.url.database,fm='main',err=True,level='Error')

    with engine.connect() as con:
        try:
            if primaryKey and engine.dialect.name.lower() != 'sqlite':
                con.execute("ALTER TABLE `" + name + "` ADD PRIMARY KEY (`" + primaryKey + "`);")
        except Exception as e:
            print(e)
            # F.consoleLog('PRIMARY KEY not added in table : ', name,  db=engine.url.database)
            F.consoleLog('PRIMARY KEY not added in table : ', name,fm='main',level='Error')

            # F.consoleLog(e)

        try:
            if query:
                for i in query:
                    con.execute(i)
        except Exception as e:
            F.consoleLog('Error while executing query in table ', name, e, query , db=engine.url.database,err=True,level='Error')
    return returnValue

def storePrimilClean(prelimClean, machineId,localMachineDb, database,procTime ):
    """
    Store preliminary clean data in the database.

    Parameters:
    - prelimClean (DataFrame): DataFrame containing preliminary clean data.
    - machineId : Identifier for the machine.
    - localMachineDb: Local database connection.
    - database : Name of the database.
    - procTime : Processing time.

    Returns:
    - bool: True if storing is successful, False otherwise.
    """

    # dfToReplaceInPelimClean = dfToReplaceInPelimClean.drop(['No'], axis=1, errors='ignore')


    dataType = {'fnTime':sqlalchemy.types.Text(length=4294967295)}
    prelimClean['fnTime'] =  prelimClean['fnTime'].map(str)
    try:
        isSucsess = storeTableToDb(prelimClean,str(machineId) + C.PRELIMCLEAN + C.SAVENAME,localMachineDb,ifExists='append',indexBool=True,dType=dataType,chunksize=1000,totalWaittime=60  )
        # prelimClean.to_sql(str(machineId) + C.prelimClean + C.savename, localDb, if_exists='append', index=True, chunksize=1000, dtype=dataType)
        # prelimClean.to_sql(str(machineId) + C.prelimClean + C.savename, partLocalDb, if_exists='append', index=True, chunksize=1000, dtype=dataType)
        if isSucsess:
            return True
        else:
            return False
    except Exception as e:
        F.consoleLog('Fail to stor prelimClean table', e,mId=machineId, db=database, tim=procTime,err=True,fm='main',level='Error')
        return False
        