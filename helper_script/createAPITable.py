''' This file is used to create API Table'''

import traceback

try:
    import faulthandler
    faulthandler.enable()
    import pandas as pd
    from sqlalchemy import create_engine
    import datetime as dt
    import time
    from v3code.confige import main as C
    from v3code import functions as F
    from v3code.DBhelper import main as D
    import argparse
    from datetime import datetime

    def updateNowTime(now):
        """
        Rounds the given datetime object to the nearest quarter-hour.

        Parameters:
        - now (datetime): The datetime object to be rounded.

        Returns:
        datetime: The rounded datetime object.

        This function takes a datetime object as input and rounds the minute component
        to the nearest quarter-hour. For example, if the input datetime has a minute
        between 0 and 14, it sets the minute to 0. If the minute is between 15 and 29,
        it sets the minute to 15, and so on.

        Example Usage:
        updateNowTime(datetime.now())
        """

        minute = now.minute
        if now.minute in list(range(0,15)):
            minute = 0
        elif now.minute in list(range(15,30)):
            minute = 15
        elif now.minute in list(range(30,45)):
            minute = 30
        elif now.minute in list(range(45,60)):
            minute = 45
        now = now.replace(minute=minute, second=0, microsecond = 0)
        return now



    def createAPITable(machineId, engineLoad,iscustom, factoryData ):
        """
        Analyzes production data and generates API table entries based on specified parameters.

        Parameters:
        - machineId : The ID of the machine for which data is analyzed.
        - engineLoad : The engine load used for querying the database.
        - iscustom : A flag indicating whether custom factory data should be considered.
        - factoryData (list): A list containing factory-specific data.

        Returns:
        None

        The function retrieves the last date from the 'analyticsGraphDataApi' table in the database.
        It then queries the 'analyticsGraphData' table for production data for the specified machine
        from the last date onwards. The function calculates various production metrics and logs
        the results. If iscustom is True, it filters the data based on custom factory start and end times.

        Production Metrics:
        - productionTime: Total time in hours the machine was in production.
        - setappTime: Total time in hours the machine was in setup/approval state.
        - noProductionTime: Total time in hours the machine was in a no-production state.

        Percentage Metrics:
        - runningPer: Percentage of time the machine was in the running state.
        - waitingPer: Percentage of time the machine was in the waiting state.
        - stopPer: Percentage of time the machine was in the stopped state.
        - offPer: Percentage of time the machine was in the off state.
        - nodataPer: Percentage of time the machine was in the nodata state.

        The function logs the results for each date and stops after processing 50 entries.

        Note: The function uses a console log utility 'F.consoleLog' for logging.

        Example Usage:
        createAPITable(123, engine, True, [{'factoryId': 1, 'factoryStartTime': 8, 'factoryEndTime': 17}])
        """

        startTime = time.time()
        lastDateInApiTable = D.readTableFromDb(engineLoad, queryString='''SELECT `date` FROM analyticsGraphDataApi ORDER BY date desc limit 1''')



        if isinstance(lastDateInApiTable, str):
            lastDateInApiTable = datetime(year=2000, month=1, day=1, hour=0, minute=0, second=0)
        else:
            lastDateInApiTable['date'] = pd.to_datetime(lastDateInApiTable['date'])
            lastDateInApiTable['date'] = lastDateInApiTable['date'].dt.strftime('%Y-%m-%d %H:%M:%S')
            lastDateInApiTable = lastDateInApiTable.iloc[0,0]
        F.consoleLog('lastDateInApiTable ',lastDateInApiTable)
        apiTable = D.readTableFromDb(engineLoad, queryString=f''' SELECT * FROM analyticsGraphData where machineId={machineId} and `date`>='{lastDateInApiTable}';''')
        count = 0
        for date,dateData in apiTable.groupby('date'):
            if iscustom:
                start = date.replace(hour=factoryData[0]['factoryStartTime'], minute = 0, second=0)
                end = (date+dt.timedelta(days=1)).replace(hour=factoryData[0]['factoryEndTime'], minute = 0, second=0)
                dateData = apiTable[(apiTable['dateHour']>=start )& (apiTable['dateHour']<= end) ]
                F.consoleLog(f'custom factory date{date} strattime {start} end time {end} ')

            productionData = dateData[dateData['machineStatus']=='0']
            productionTime = productionData['duration'].sum()
            setappTime = dateData[dateData['machineStatus']=='1']['duration'].sum()
            noProductionTime = dateData[dateData['machineStatus']=='2']['duration'].sum()

            runningTime = productionData[productionData['state']=='running']['duration'].sum()
            waitingTime = productionData[productionData['state']=='waiting']['duration'].sum()
            stopTime = productionData[productionData['state']=='stopped']['duration'].sum()
            offTime = productionData[productionData['state']=='off']['duration'].sum()
            nodataTime = productionData[productionData['state']=='nodet']['duration'].sum()


            runningPer = 0
            waitingPer = 0
            stopPer = 0
            offPer = 0
            nodataPer = 0

            if productionTime !=0:
                runningPer = round(((runningTime*100)/productionTime),1)
                waitingPer = round(((waitingTime*100)/productionTime),1)
                stopPer = round(((stopTime*100)/productionTime),1)
                offPer = round(((offTime*100)/productionTime),1)
                nodataPer = round(((nodataTime*100)/productionTime),1)


            productionTime = round(((productionData['duration'].sum())/3600),1)
            setappTime = round((setappTime/3600),1)
            noProductionTime = round((noProductionTime/3600),1)

            F.consoleLog(f'''
            >> {factoryData[0]['factoryId']}
            >> {machineId} 
            >> {date} 
            >> productionTime = {productionTime} 
            >> setappTime = {setappTime}
            >> noProductionTime = {noProductionTime}
            >> runningPer = {runningPer}
            >> waitingPer = {waitingPer}
            >> stopPer = {stopPer}
            >> offPer = {offPer}
            >> nodataPer = {nodataPer}
            
            ''')
            count = count+1
            if count >50:
                break
        F.consoleLog('taken ', time.time()-startTime, 'for 50 loop')



    def createDashboardTables(database,machineIds, engineLoad,factoryTable):
        """
        Creates dashboard tables for multiple machines based on specified parameters.

        Parameters:
        - database (str): The name or identifier of the database.
        - machineIds (list): List of machine IDs for which dashboard tables are created.
        - engineLoad (object): The engine load used for querying the database.
        - factoryTable (DataFrame): DataFrame containing factory-specific data.

        Returns:
        None
        """

        try:
            factoryTable = factoryTable.to_dict('records')
            # facId = int(re.findall(r'\d+', database)[0])
            factoryData = list(filter(lambda x:x['factoryId']==int(database[14:]),factoryTable))

            for machineId in machineIds:
                createAPITable(machineId, engineLoad,factoryData[0]['factoryTimeFlag'] =='custom', factoryData )

        except Exception as e1:
            F.consoleLog('error while creating table for visualizer ', e1)





    # Get factory/machine name from command line
    # construct the argument parse
    ap = argparse.ArgumentParser()
    ap.add_argument("-f", "--factory_name", required=True, help='Name of factories coma separated ex.  "Precima Production AB, Momento AB"')
    args = vars(ap.parse_args())


    # factoryNames ['Precima Production AB', ' Momento AB']
    factory = args['factory_name'].strip()



    # reading confugration
    database = C.source_credentials[factory]['dbName']
    sourceIp = C.source_credentials[factory]['dbIp']
    loadTable = C.load_data[factory]['loadTable']

    # connection with database

    engineLoad = D.connectLoad(factory)
    localDb=create_engine(f'sqlite:///Database/{sourceIp}_{database}_DB.db')
    loadMain = D.connectMainInLoad(factory)

    factoryTable = D.readTableFromDb(loadMain, tableName='factory')
    factoryTable = factoryTable[factoryTable['isDeleted']=='0']
    factoryTable = factoryTable[['factoryId','factoryTimeFlag','factoryStartTime','factoryEndTime' ]]



    # Reading tables
    machineTable = D.readTableFromDb(localDb, tableName=C.MACHINETABLENAME)
    machineIds = list(machineTable[machineTable[C.MCISDELETED]=='0'][C.MCMACHINEID].unique())
    lookupTable = D.readTableFromDb(localDb, queryString='SELECT * FROM ' + str(C.COLOURLOOKUPTABLENAME))
    machineIdToName = dict(zip(machineTable[C.MCMACHINEID],machineTable[C.MCMACHINENAME]))
    customMachineState = D.readTableFromDb(localDb, tableName='customMachineState')

    deletedMachines = list(machineTable[machineTable[C.MCISDELETED]=='1'][C.MCMACHINEID].unique())



    try:
        createDashboardTables(database,machineIds, engineLoad,factoryTable)
    except Exception as e:
        F.consoleLog('error while calling create vertual machine table ', e)


except Exception as e:
    traceback.print_exc()

finally:
    #disconnet from database
    engineLoad.dispose()
    localDb.dispose()
