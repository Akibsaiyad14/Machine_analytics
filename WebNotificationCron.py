''' WebNotificationCron is Used to delete old data from notificationApi and add New Data
'''

try:
    import pandas as pd
    from sqlalchemy import create_engine
    import time
    from v3code.confige import main as C
    from v3code.timeZoneHelper import main as T
    startTime = time.time() #To track execution time of script

    # static configs
    # test env
    USERNAME = 'username'
    PASSWORD = 'password'
    HOST = C.THISSCRIPTFORIP



    def consoleLog(*msg):
        """
        Print log messages if debugging is enabled.

        Parameters:
        - msg: Variable number of message strings to be logged.

        Returns:
        None

        This function prints log messages with a '[+info]' prefix to the console.
        Additionally, it appends the log messages to the 'notificationCron_log.txt' file.

        """
        print('[+info] ', end=' ')
        for i in msg:
            print(i, end=' ')
        print()
        print()
        with open("notificationCron_log.txt",'a', encoding= 'utf-8') as f:
            line = '\n[+info] '
            for i in msg:
                line =line + str(i)+' '
            line=line+ ' \n'

            f.write(line)

    def readTableFromDb(engine, tableName=None, queryString=None):
        """
        Read table from the database and return a pandas DataFrame.

        Parameters:
        - engine: SQLAlchemy engine object for database connection.
        - tableName (str): Name of the table to be read.
        - queryString (str): SQL query string to be executed for reading.

        Returns:
        pandas.DataFrame or str: DataFrame containing the table data if successful, 'notExist' if an error occurs.

        This function reads data from the specified table or executes the provided query using the given database engine.
        It returns a pandas DataFrame with the retrieved data.
        If an error occurs during the execution, the function prints the error and returns 'notExist'.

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
        except Exception as e1:
            print('error is occured ', e1)
            return 'notExist'
        return None

    def runQuery(engine,  queryList = [], isLog=False):
        """
        Run queries in the database.

        Parameters:
        - engine: SQLAlchemy engine object for database connection.
        - queryList (list): List of SQL queries to be executed.
        - isLog (bool): If True, log queries before execution.

        Returns:
        None

        This function executes a list of SQL queries using the provided database engine.
        If isLog is True, it logs each query before execution.
        If an error occurs during execution, the function logs the error (if isLog is True).

        """
        query =''
        try:
            with engine.connect() as con:
                for query in queryList:
                    if isLog:
                        consoleLog(query)
                    con.execute(query)
        except Exception as e2:
            if isLog:
                consoleLog('Fail to run qury',query, e2)

    def makeConnection(username, password, host, port=3306, database=''):
        """
        Make a connection with the database using SQLAlchemy.

        Parameters:
        - username (str): Username for database authentication.
        - password : Password for database authentication.
        - host (str): Database host address.
        - port : Port number for the database connection (default is 3306).
        - database (str): Name of the database to connect to.

        Returns:
        SQLAlchemy engine object: Engine object for the established database connection.

        This function creates a connection to a MySQL database using the provided credentials.
        It returns an SQLAlchemy engine object for interacting with the database.

        """
        port = str(port)
        engine = create_engine(f'mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database}')
        return engine

    def deleteDataOlderThanAMonth():
        """
        Delete data older than a month from MTCLive and IOLive tables.

        Returns:
        None

        This function performs the following tasks:
        1. Reads data older than a month from MTCLive and IOLive tables.
        2. Backs up the data to CSV files in the 'dataBackup' directory.
        3. Constructs delete queries for the old data.
        4. Executes the delete queries on the corresponding tables.
        5. Logs the queries and the current time using the consoleLog method.
        6. If an error occurs during execution, it prints an error message and suggests sending an email.

        """
        errormsg = ''
        mtclivedatatoBackup = readTableFromDb(engineLoad,queryString='''select * FROM MTCLive where starttime <=DATE_SUB(NOW(), INTERVAL 30 DAY)''')
        iolivedatatoBackup = readTableFromDb(engineLoad,queryString='''select * FROM IOLive where starttime <=DATE_SUB(NOW(), INTERVAL 30 DAY)''')

        quary1 = []
        if not isinstance(mtclivedatatoBackup, str):
            try:
                mtclivedatatoBackup.to_csv(f'dataBackup/r_nytt_factory{factoryId}/MTCLive_{procTime.date()}.csv')
                quary1.append('''delete FROM MTCLive where starttime <=DATE_SUB(NOW(), INTERVAL 30 DAY)''')
            except Exception as e1:
                errormsg = str(e1)
                consoleLog(e1)

        if not isinstance(iolivedatatoBackup, str):
            try:
                iolivedatatoBackup.to_csv(f'dataBackup/r_nytt_factory{factoryId}/IOLive_{procTime.date()}.csv')
                quary1.append('''delete FROM IOLive where starttime <=DATE_SUB(NOW(), INTERVAL 30 DAY)''')
            except Exception as e2:
                errormsg = str(e2)
                consoleLog(e2)

        consoleLog(quary1,' currunt time is ', procTime,f'r_nytt_factory{factoryId}' )
        runQuery(engineLoad, quary1)
        if errormsg:
            print('send mail')
            # Some Arguments are not given in below function there for it is commented temporary
            # F.sendEmail(C.emailReciver, 'Fail to take backup IOLiVE And MTClive', f'Error : {errormsg}')



    loadMain = makeConnection(USERNAME, PASSWORD, HOST, port=3306, database='r_nytt_main')
    factoryTable = readTableFromDb(loadMain, tableName='factory')
    factoryTable = factoryTable[factoryTable['isDeleted']=='0']
    factoryTable = factoryTable[['factoryId','factoryTimeFlag','factoryStartTime','factoryEndTime' ]]
    factoryTable = factoryTable.to_dict('records')
    for factoryId in factoryTable:
        procTime = T.getCurruntTime(f'r_nytt_factory{factoryId}')

        factoryId= factoryId['factoryId']
        engineLoad = makeConnection(USERNAME, PASSWORD, HOST, port=3306, database=f'r_nytt_factory{factoryId}')


        quary = f''' DELETE from notificationApiData where notificationId not in
                    (SELECT notificationId from notification where isDeleted = '0'
                    and commentFlag = '1'  and ((respondTime >  '{procTime.strftime("%Y-%m-%d")}'
                    and status = '1') or (addedDate >  '{procTime.strftime("%Y-%m-%d")}' and status = '0') )) '''
        consoleLog(quary,' currunt time is ', procTime,f'r_nytt_factory{factoryId}' )
        runQuery(engineLoad, [quary])




        deleteDataOlderThanAMonth()



except Exception as e:
    print(e)
