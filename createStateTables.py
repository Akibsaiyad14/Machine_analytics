'''createStateTable: is working to analize wait and stop
    state of machines

'''

import traceback

try:
    import pandas as pd
    from sqlalchemy import create_engine
    # import datetime
    import time
    import numpy as np
    from v3code.confige import main as C
    from v3code import functions as F
    from v3code.DBhelper import main as D
    from v3code.socketHelper import main as S
    import argparse
    import os
    from v3code.timeZoneHelper import main as T


    socket = S.connectSocket()


    def createSetupTable(localMachineDb1,database1,machineId1,engineLoad1,factory1,reqcols1,procTime1):

        """
        Create a setup table for a specific machine based on its Id.

        Parameters:
        - localMachineDb1 : Local machine database engine.
        - database1 (str): Database name.
        - machineId1 (str): Unique identifier for the machine.
        - engineLoad1 (object): Database engine object for storing the setup table.
        - factory1 : Factory information.
        - reqcols1 (str): Required columns to select from the PRELIMCLEAN table, column name seprated by coma.
        - procTime1 (datetime): Processing time for the operation.

        Returns:
        None

        This function creates a setup table for a specific machine identified by its unique machineId.
        It reads data from the local machine database, filters records with machineStatus '1', and creates a setup table.
        The setup table is then stored in the specified database using the provided engineLoad object.


        """
        setupTable = D.readTableFromDb(localMachineDb1, queryString=f'''SELECT {reqcols1} from `{machineId1}{C.PRELIMCLEAN}{C.SAVENAME}` where machineStatus='1' ''')
        if not isinstance(setupTable, str):
            if not setupTable.empty:
                D.storeTableToDb(setupTable, f'{machineId1}setupTable',engineLoad1)
                F.consoleLog('Created setup table for machineId', machineId1,factory1, mId=machineId1, db=database1,tim=procTime1,fm='state',level='Info')


    def readLastLogId(machineId1,procTime1,localMachineDb1,database1):
        ''' 
            Read the lastLogId from the StateTableLastLogId for a specific machine.

            Parameters:
            - machineId1 : Unique identifier for the machine.
            - procTime1 (datetime): Processing time for the operation.
            - localMachineDb1 :Local machine database engine.
            - database1 (str): Database name.

            Returns:
            int: The lastLogId retrieved from the StateTableLastLogId. Returns 0 if no records are found.

            This function reads the lastLogId from the 'stateTableLastLogId' table by querying the local machine database.
            It retrieves the last logId entry based on the timestamp, and if records are found, it returns the lastLogId.
            If no records are found, it returns 0.
        '''
        data = D.readTableFromDb(localMachineDb1, queryString='''SELECT * from `stateTableLastLogId` ORDER by time DESC LIMIT 1;''')
        lastId = 0
        if not data.empty:
            lastId = int(data.loc[0,'logId'])
        F.consoleLog(f''' lastLogId for state tables is, {lastId} machineId {machineId1}  ''', mId=machineId1, db=database1,tim=procTime1,fm='state',level='Info')
        return lastId

    def warningEntryTable(engineLoad1,procTime1 ,machineId1,database1):
        ''' Add warning entries to the warningFlagData table based on the notificationApiData.

            Parameters:
            - engineLoad1 : The engine where the tables are located.
            - procTime1 (datetime) : The processing time, Current Sweden time.
            - machineId1: The machine ID for which warnings are being added.
            - database1 (str): The name of the database.

            Returns:
            None

            This function reads entries from the notificationApiData table where 
            status is '0', commentFlag is '1', and machineId matches the provided machineId. 
            It then updates the warningFlagData table accordingly. If warning entries are 
            found, it sets the warningFlag to '1' for the specified machineId. 
            If no warning entries are found, it deletes the entry for the machineId from the warningFlagData table.
            Note:
            - The function uses the `D.readTableFromDb`,runQuery`, and `F.consoleLog` functions for reading, updating, and logging data in databases.

        '''
        # SELECT * FROM r_nytt_factory5.473stoppedStateBetalogWithState where status='0' and commentFlag='1' and upperLimit=0 and originalTime>='2022-04-13 00:00:00';
        warningEntry = D.readTableFromDb(engineLoad1, queryString=f'''SELECT * FROM notificationApiData where status='0' and commentFlag='1' and machineId= {machineId1}; ''')
        if not warningEntry.empty:
            # warningFlagData = warningFlagData.append({'machineId': machineId,  'warningFlag': 1}, ignore_index=True)
            D.runQuery(engineLoad1, [f''' REPLACE warningFlagData set warningFlag='1', machineId='{machineId1}' '''])
        else:
            D.runQuery(engineLoad1, [f''' Delete from  warningFlagData where machineId={machineId1} '''])
        F.consoleLog("warningEntry",warningEntry , mId=machineId1, db=database1,tim=procTime1,fm='state',level='Info')

    def addEntryInNotification(prelimClean1,notificationTableOrignal1,machineTable1,machineId1,columnsInNotificationTable1,state1,engineLoad1,machineType1,machineName1,database1,procTime1 ):
        ''' Add entries in the Notification table if missing.

            Parameters:
            - prelimClean1 (DataFrame): The prelimeClean Table data.
            - notificationTableOrignal1 (DataFrame): The original Notification table data.
            - machineTable1 (DataFrame): The machine table data.
            - machineId1 : The machine ID for which entries are being added.
            - columnsInNotificationTable1 (list): The list of columns in the Notification table.
            - state1 (str): The state of the machine ('waiting' or 'stopped').
            - engineLoad1 (str): The engine where the tables are located.
            - machineType1 (str): The type of the machine.
            - machineName1 (str): The name of the machine.
            - database1 (str): The name of the database.
            - procTime1 (Datetime): The processing time.

            Returns:
            - notificationTime1 (int): The notification time based on the machine state.
            - prelimClean1 (DataFrame): The updated prelimeCleane data.

            This function adds entries in the Notification table based on the machine's state ('waiting' or 'stopped'). It reads data from the preliminary cleaned data,
            filters entries based on the notification time, and then adds entries to the Notification table if they are missing. 
            The entries are specific to the machine state and include information about the machine's waiting or stopped status.
             
            Note:
            - The function uses the `D.readTableFromDb`, `D.runQuery`, and `F.consoleLog` functions for reading, updating, and logging data in databases.

        '''
        if state1 == 'waiting':
            notificationTime1 = machineTable1[machineTable1['machineId']==machineId1].iloc[0]['prolongedWait'] #.loc[0,'prolongedWait']
            notificationTable = notificationTableOrignal1[notificationTableOrignal1['type']=='Wait']

            # we are in waiting if there any notification of stop its wrong remove them
            prelimClean1.loc[prelimClean1['type']=='Stop',columnsInNotificationTable1] = np.nan

        if state1 =='stopped':
            notificationTime1 =  machineTable1[machineTable1['machineId']==machineId].iloc[0]['prolongedStop'] #.loc[0,'prolongedStop']
            # notificationTable D readTableFromDb(engineLoad1, queryString=f"SELECT * FROM notification where machineId='{machineId}'  and type='Stop';")
            notificationTable = notificationTableOrignal1[notificationTableOrignal1['type']=='Stop']

            # we are in stopped if there any notification of Wait its wrong remove them
            prelimClean1.loc[prelimClean1['type']=='Wait',columnsInNotificationTable1] = np.nan

        notificationTime1 = int(notificationTime1) *60
        logIdFromNotification = notificationTable.loc[:, 'Notification'+C.IDLOG].tolist()


        # if timeDiff is less than notification time , remove entry from notification table
        prelimClean1.loc[prelimClean1['timeDiff']<notificationTime1,columnsInNotificationTable] = np.nan


        # get all entry that have time more thant notification but notification is not generated
        prelimClean1['notificationMissing'] = np.where( (~(prelimClean1[C.IDLOG].isin(logIdFromNotification)) & (prelimClean1['timeDiff']>notificationTime1)),1,0 )


        # add entry in notification table
        if state1 == 'waiting':
            logids = list(prelimClean1[prelimClean1['notificationMissing']==1][C.IDLOG].unique())
            for logIdData in logids:
                with engineLoad1.connect() as con:
                    # prelimClean1.loc[prelimClean1[C.idLog]==logIdData , C.timeOriginal ]
                    addedDate =prelimClean1.loc[prelimClean1[C.IDLOG]==logIdData , C.TIMEORIGINAL ].values.min()
                    # addedDate =prelimClean1.loc[prelimClean1[C.idLog]==logIdData , C.timeOriginal ].values[0]
                    addedDate = pd.to_datetime(str(addedDate))
                    addedDate = addedDate.strftime("%Y-%m-%d %H:%M:%S")
                    try:
                        reason = ''
                        reasonId = ''
                        toolid = ''

                        if machineType1 == '2':
                            # get reson id
                            q = engineLoad1.execute(f'''SELECT EmergencyStop FROM mtConnect where mtConnectId = {int(logIdData)};''')
                            reason = q.fetchone()[0]
                            if reason is None:
                                reason = ''
                            if reason.strip() in C.MtConnectReason:
                                reasonId = C.MtConnectReason[reason.strip()]


                            # get toolid
                            q = engineLoad1.execute(f'''SELECT toolid FROM mtConnect where mtConnectId = {int(logIdData)};''')
                            toolid = q.fetchone()[0]
                            if toolid is None:
                                toolid = ''

                        reason = reason.strip()
                        if reasonId == '':
                            if toolid =='':
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`, `isDeleted`, `flag`, `logId`,
                                     `categoryId`, `status`, `comment`, `otherReason`, `respondTime`, `responderId`,
                                     `commentFlag`, `type`, `reasonId`, `analyticsType`)
                                     VALUES ( '{machineName1} waiting. Please explain reason for breakdown.', '0',
                                     '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0', "{reason}",
                                     '', '{addedDate}', '0', '1', 'Wait', '5', '1');'''
                            else:
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`, `analyticsType`,
                                `toolid`) VALUES ( '{machineName1} waiting. Please explain reason for breakdown.',
                                '0', '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                "{reason}", '', '{addedDate}', '0', '1', 'Wait', '5', '1','{toolid}');'''
                        else:
                            if toolid =='':
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`, `analyticsType`)
                                VALUES ( '{machineName1} waiting. Please explain reason for breakdown.', '0',
                                '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                "{reason}", '', '{addedDate}', '0', '1', 'Wait', '{reasonId}', '1');'''
                            else:
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                        `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                        `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`, `analyticsType`,
                                        `toolid`) VALUES ( '{machineName1} waiting. Please explain reason for breakdown.',
                                        '0', '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                        "{reason}", '', '{addedDate}', '0', '1', 'Wait', '{reasonId}', '1','{toolid}');'''
                        con.execute(f''' DELETE from notification where analyticsType = '1' and logId = {logIdData} ''')
                        con.execute(qury)
                    except Exception as e1:
                        F.consoleLog('fail to add entry in notification table ', e1 , mId=machineId, db=database1,tim=procTime1,err=True,fm='state',level='Error')


        if state1 =='stopped':
            logids = list(prelimClean1[prelimClean1['notificationMissing']==1][C.IDLOG].unique())
            for logIdData in logids:
                with engineLoad1.connect() as con:
                    addedDate =prelimClean1.loc[prelimClean1[C.IDLOG]==logIdData , C.TIMEORIGINAL ].values.min()
                    # addedDate =prelimClean1.loc[prelimClean1[C.idLog]==logIdData , C.timeOriginal ].values[0]
                    addedDate = pd.to_datetime(str(addedDate))
                    addedDate = addedDate.strftime("%Y-%m-%d %H:%M:%S")

                    try:
                        reason = ''
                        reasonId = ''
                        toolid = ''
                        if machineType1 == '2':
                            # get reson id
                            q = engineLoad1.execute(f'''SELECT EmergencyStop FROM mtConnect where mtConnectId = {int(logIdData)};''')
                            reason = q.fetchone()[0]
                            if reason is None:
                                reason = ''
                            if reason.strip() in C.MtConnectReason:
                                reasonId = C.MtConnectReason[reason.strip()]

                            # get toolid
                            q = engineLoad1.execute(f'''SELECT toolid FROM mtConnect where mtConnectId = {int(logIdData)};''')
                            toolid = q.fetchone()[0]
                            if toolid is None:
                                toolid = ''


                        reason = reason.strip()

                        if reasonId == '':
                            if toolid =='':
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                        `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                        `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`, `analyticsType`)
                                        VALUES ( '{machineName} stopped. Please explain reason for breakdown.', '0',
                                        '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                        "{reason}", '', '{addedDate}', '0', '1', 'Stop','5', '1');'''
                            else:
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                        `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                        `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`,
                                        `analyticsType`,`toolid`) VALUES ( '{machineName} stopped. Please explain reason for breakdown.',
                                        '0', '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                        "{reason}", '', '{addedDate}', '0', '1', 'Stop','5', '1','{toolid}');'''
                        else:
                            if toolid =='':
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                        `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`,
                                        `otherReason`, `respondTime`, `responderId`, `commentFlag`, `type`,
                                        `reasonId`, `analyticsType`) VALUES ( '{machineName} stopped. Please explain reason for breakdown.',
                                        '0', '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                        "{reason}", '', '{addedDate}', '0', '1', 'Stop', '{reasonId}', '1');'''
                            else:
                                qury = f'''INSERT INTO `notification` ( `notificationText`, `userId`, `machineId`, `addedDate`,
                                        `isDeleted`, `flag`, `logId`, `categoryId`, `status`, `comment`, `otherReason`,
                                        `respondTime`, `responderId`, `commentFlag`, `type`, `reasonId`, `analyticsType`,
                                        `toolid`) VALUES ( '{machineName} stopped. Please explain reason for breakdown.',
                                        '0', '{machineId}', '{addedDate}', '0', '0', '{int(logIdData)}', '0', '0',
                                        "{reason}", '', '{addedDate}', '0', '1', 'Stop', '{reasonId}', '1','{toolid}');'''


                        con.execute(f''' DELETE from notification where analyticsType = '1' and logId = {logIdData} ''')
                        con.execute(qury)
                    except Exception as e2:
                        F.consoleLog('fail to add entry in notification table ', e2, mId=machineId, db=database1,tim=procTime1,err=True,fm='state',level='Error')
        return notificationTime1,prelimClean1

    # Get factory/machine name from command line
    # construct the argument parse
    ap = argparse.ArgumentParser()
    # ap.add_argument("-f", "--factory_name", default='test_nytt', help='Name of factories coma separated ex.  "Precima Production AB, Momento AB"')
    # ap.add_argument("-m", "--machine_id", help='machine id ',default='833', required=False )
    ap.add_argument("-f", "--factory_name", required=True, help='Name of factories coma separated ex.  "Precima Production AB, Momento AB"')
    ap.add_argument("-m", "--machine_id", help='machine id ',default='all', required=False )
    args = vars(ap.parse_args())



    # factoryNames ['Precima Production AB', ' Momento AB']
    factory = args['factory_name'].strip()

    database = C.source_credentials[factory]['dbName']
    sourceIp = C.source_credentials[factory]['dbIp']
    loadTable = C.load_data[factory]['loadTable']




    machineIsSpecified = args['machine_id'].split(',')
    machineIsSpecified = [i.strip() for i in machineIsSpecified] #remove unnecessary space
    F.consoleLog('slected machines for create state table are ', machineIsSpecified,  db=database,fm='state', level='Info')

    # reading confugration
    # database = C.source_credentials[factory]['dbName']
    # sourceIp = C.source_credentials[factory]['dbIp']
    # loadTable = C.load_data[factory]['loadTable']

    # connection with database
    engineLoad = D.connectLoad(factory)
    localDb=create_engine(f'sqlite:///Database/{sourceIp}_{database}_DB.db')
    # loadMain = F.connectMainInLoad(factory)

    # Reading tables
    machineTable = D.readTableFromDb(localDb, tableName=C.MACHINETABLENAME)

    # get machineId from machine table
    notDeletedMachineIds = list(machineTable[machineTable[C.MCISDELETED]=='0'][C.MCMACHINEID].unique())
    machineIds = notDeletedMachineIds
    if machineIsSpecified != ['all']:
        machineIds = [ int(i) for i in machineIsSpecified ]



    # getting currunt time for reason flag
    procTime = T.getCurruntTime(database)

    # warningFlagData = pd.DataFrame(columns=['machineId','warningFlag'])
    for machineId in machineIds:
        if os.path.exists(f'runningFactory/{factory}_{machineId}_state'):
            F.consoleLog(f'previous statetable process is running on factory {factory}_{machineId} ', mId= machineId,db=database,tim=procTime,fm='state',level='Warning')
            continue
        else:
            F.consoleLog(f'created folder {factory}_{machineId}_state' , mId= machineId,db=database,tim=procTime,fm='state',level='Info')
            os.mkdir(f'runningFactory/{factory}_{machineId}_state')


        startTime = time.time() #To track execution time of script
        localMachineDb = create_engine(f'sqlite:///Database/{sourceIp}_{database}_{machineId}.db')
        D.runQuery(localMachineDb, [''' CREATE TABLE if not EXISTS "stateTableLastLogId" ("time"	BLOB UNIQUE, "logId"	INTEGER); '''])
        D.runQuery(localMachineDb, ['''DELETE FROM `stateTableLastLogId` WHERE `time` < date('now','-10 day'); '''])
        lastLogId = readLastLogId(machineId,procTime,localMachineDb, database)

        # check if machine is delted
        if machineId not in notDeletedMachineIds:
            os.rmdir(f'runningFactory/{factory}_{machineId}_state')
            F.consoleLog('deleted machineId is in process create state table', machineId, factory, mId=machineId, db=database,tim=procTime,fm='state' ,level='Info')
            continue

        # get type of machine and name of machine
        machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
        machineName = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'machineName'].iloc[0]

        # if machineType =='4':
        #     F.consoleLog(f'machine Id {machineId} is of type Io is skipped for statetables')
        #     continue

        # create setup table
        reqcols = f'''{C.TIMEORIGINAL},{ C.IDLOG}, {C.LIGHTSTATUS},state,isFromStateLog,machineStatus,timeDiff '''
        createSetupTable(localMachineDb,database,machineId,engineLoad,factory,reqcols,procTime)


        # read prelim clean table
        # if machineType == '2': #MT CONNECT
        #     prelimClean = D.readTableFromDb(localDb, queryString=f'''SELECT {reqcols} from `{machineId}{C.prelimClean}{C.savename}` where isFromStateLog=0 and machineStatus='0' and logId >= {lastLogId} ORDER by `originalTime` ''')
        # else:
        prelimClean = D.readTableFromDb(localMachineDb,
                        queryString=f'''SELECT {reqcols} from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` where isFromStateLog=0 and machineStatus='0' and logId >= {lastLogId} ORDER by `originalTime` LIMIT 600000 ''')

        print(prelimClean)
        # continue if there is no prelim clean table for this machineId
        if isinstance(prelimClean, str):
            os.rmdir(f'runningFactory/{factory}_{machineId}_state')
            continue
        if prelimClean.empty:
            os.rmdir(f'runningFactory/{factory}_{machineId}_state')
            F.consoleLog('prelim clean is empty', mId=machineId, db=database,tim=procTime,fm='state',level='Info')
            continue
        prelimClean[C.TIMEORIGINAL] = pd.to_datetime(prelimClean[C.TIMEORIGINAL])



        # Handel dublicate entry of logid, we have splited entry with time so we need to merge them back
        # like logid 1 is from 1:30:00 to 2:30:00 we have splitted this time with same log id , so we need to merge them back
        dublicateLogId = list(set(list(prelimClean[prelimClean[C.IDLOG].duplicated()][C.IDLOG].values)))
        timeDiffDict = {}
        for id1 in dublicateLogId:
            timeDiffDict[id1] = prelimClean[prelimClean[C.IDLOG]== id1]['timeDiff'].sum()

        prelimClean.drop_duplicates(subset=[C.IDLOG], keep='first', inplace=True)

        for id2 in dublicateLogId:
            prelimClean.loc[prelimClean[C.IDLOG]==id2, 'timeDiff'] = timeDiffDict[id2]


        if  isinstance(prelimClean, str):
            os.rmdir(f'runningFactory/{factory}_{machineId}_state')
            continue
        if prelimClean.empty:
            F.consoleLog('create state table line no 223 prelim clean is empty', mId=machineId, db=database,tim=procTime,fm='state',level='Warning')
            os.rmdir(f'runningFactory/{factory}_{machineId}_state')
            continue

        # read notification table
        notificationTableOrignal = D.readTableFromDb(engineLoad, queryString=f"SELECT * FROM notification where machineId='{machineId}' and logId>={lastLogId};")
        notificationTableOrignal = notificationTableOrignal.rename(columns={C.IDLOG: 'Notification'+C.IDLOG})
        columnsInNotificationTable = notificationTableOrignal.columns



        prelimClean[C.IDLOG] = prelimClean[C.IDLOG].astype(float)
        notificationTableOrignal['Notification'+C.IDLOG] = notificationTableOrignal['Notification'+C.IDLOG].astype(float)
        # merge notification and prelime clean table
        ConcatedDF = pd.merge(prelimClean, notificationTableOrignal, how="left", left_on=C.IDLOG, right_on='Notification'+C.IDLOG) #on=[C.idLog],

        # Identify dublicates
        ConcatedDF = ConcatedDF.sort_values([C.TIMEORIGINAL,C.IDLOG],ascending=[True,True]) # sort log by logid

        #create group of entry that have same state
        states = ConcatedDF.state.unique()
        states = {states[i] : i for i in range(len(states))}
        ConcatedDF['stateNumber'] = ConcatedDF.state.map(states)
        ConcatedDF['group'] =(ConcatedDF['stateNumber'].shift() != ConcatedDF['stateNumber']).cumsum()
        maxGroup = ConcatedDF['group'].max()
        newLastLogId = ConcatedDF[ConcatedDF['group'] == maxGroup]['logId'].min()



        #  create state table of configured state only
        for state in C.CREATESTATETABLEOF:
            prelim_Clean = ConcatedDF[ConcatedDF['state']==state]


            notificationTime,prelim_Clean = addEntryInNotification(prelim_Clean,notificationTableOrignal,machineTable,machineId,columnsInNotificationTable,state,engineLoad,machineType,machineName,database,procTime)

            # add dummy value of user id / machineId
            prelim_Clean[C.BETALOGMACHINECOL] = machineId
            prelim_Clean['userId'] = 0
            prelim_Clean['isToIgnore'] = 0


            for a in prelim_Clean.groupby(prelim_Clean['group']):
                if len(a[1]) >1 and not a[1].NotificationlogId.isna().all():
                    totalTimeDiff = int(a[1]['timeDiff'].sum())
                    minTime = a[1]['originalTime'].min()
                    prelim_Clean.loc[prelim_Clean.index.isin(a[1].index),'isToIgnore' ] =1
                    subDf = a[1].loc[a[1].NotificationlogId.notna()]

                    prelim_Clean.loc[subDf.index.max(),'isToIgnore' ] =0
                    prelim_Clean.loc[subDf.index.max(),'timeDiff' ] =totalTimeDiff
                    prelim_Clean.loc[subDf.index.max(),'originalTime' ] =minTime



            # clusterNumber = 1
            prelim_Clean['cluster'] =  0
            # for date,dateDf in prelim_Clean.groupby(prelim_Clean[C.timeOriginal].dt.date):
            #     for hour,hourDf in dateDf.groupby(dateDf[C.timeOriginal].dt.hour):
            #         if len(hourDf)>9:
            #             if not((hourDf['timeDiff']>notificationTime).all()):
            #                 avg = hourDf['timeDiff'].mean()
            #                 hourDf['bool'] = np.where((hourDf['timeDiff']-avg)>60, 0,1 )
            #                 ids = hourDf[hourDf['bool']==1].index
            #                 prelim_Clean.loc[prelim_Clean.index.isin(ids),'cluster' ] =clusterNumber
            #                 clusterNumber=clusterNumber+1
            # prelim_Clean.loc[prelim_Clean.NotificationlogId.notna(), 'cluster'] = 0








            # updated upper limit column logic
            # there should be 1 if upper limit is set by user
            # there should be 0 if upper limit is unset
            if state == 'waiting':
                Upperlimit = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'waitUpperLimit'].iloc[0]
            if state == 'stopped':
                Upperlimit = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'stopUpperLimit'].iloc[0]
            # if int(Upperlimit) == 0:
            #     prelim_Clean['upperLimit'] = 0
            # else:
            #     prelim_Clean['upperLimit'] = 1
            Upperlimit = int(Upperlimit)*60
            prelim_Clean['upperLimit'] = 0
            if Upperlimit != 0:
                prelim_Clean['upperLimit'] = np.where(prelim_Clean['timeDiff']>Upperlimit, 1, 0)





            # if state == 'waiting':
            #     warningEntry = prelim_Clean[(prelim_Clean['status']=='0') & (prelim_Clean['commentFlag']=='1') &(prelim_Clean['upperLimit']==0) & (prelim_Clean[C.timeOriginal]>=(procTime-datetime.timedelta(hours=24))) ]
            #     if not(warningEntry.empty):
            #         warningFlagData = warningFlagData.append({'machineId': machineId,  'warningFlag': 1}, ignore_index=True)

            # if state == 'stopped':
            # if machineId not in warningFlagData['machineId'].unique():







            # warningEntry = prelim_Clean[(prelim_Clean['status']=='0') & (prelim_Clean['commentFlag']=='1') &(prelim_Clean['upperLimit']==0) & (prelim_Clean[C.timeOriginal]>=(procTime-datetime.timedelta(hours=24))) ]
            # if not(warningEntry.empty):
            #     # SELECT * FROM r_nytt_factory5.473stoppedStateBetalogWithState where status='0' and commentFlag='1' and upperLimit=0 and originalTime>='2022-04-13 00:00:00';
            #     # warningFlagData = warningFlagData.append({'machineId': machineId,  'warningFlag': 1}, ignore_index=True)
            #     D.runQuery(engineLoad, [f''' REPLACE warningFlagData set warningFlag='1', machineId='{machineId}' '''])
            # else:
            #     D.runQuery(engineLoad, [f''' Delete from  warningFlagData where machineId={machineId} '''])
            # F.consoleLog("warningEntry",warningEntry)





            prelim_Clean.index.name = 'No'
            prelim_Clean.index = prelim_Clean.index+1
            NAME = str(machineId) + str(state) + C.STATE +'BetalogWithState' #C.savename
            if not prelim_Clean.empty:
                # if table is not empty add data to database

                # stip ( remove space) comment
                prelim_Clean['comment'] = prelim_Clean['comment'].str.strip()
                # facId = int(re.findall(r'\d+', database)[0])
                # D.runQuery(loadMain, [f'''REPLACE INTO `analyticsStatus` (`factoryId`,`machineId`,`type`,`status`) VALUES ({database[-1]}, {machineId}, '{state}Table','1')'''])
                S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":state+"Table","status":1  } )
                D.runQuery(engineLoad, [f'''DELETE from {NAME} where logId >= {lastLogId}'''],isLog=True)
                print('prelim_Clean', prelim_Clean)
                # D.runQuery(engineLoad, [f'''DROP TABLE {name};'''])
                D.storeTableToDb(prelim_Clean, NAME, engineLoad,  indexBool=False, ifExists='append') #primaryKey='No',
                # D.runQuery(loadMain, [f''' UPDATE `analyticsStatus` SET `status`='0' WHERE `factoryId`={database[-1]} and `machineId`={machineId} and `type` = '{state}Table' '''])
                S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":state+"Table","status":0  } )

                F.consoleLog('created ', NAME,factory, mId= machineId, db= database,tim=procTime,fm='state' )

        # update last logid table
        D.runQuery(localMachineDb, [f'''INSERT INTO statetablelastlogid ("time","logId") VALUES ('{procTime}',{newLastLogId});'''],isLog=True)
        warningEntryTable(engineLoad,procTime ,machineId, database)
        localMachineDb.dispose()
        F.consoleLog(f''' created statetables took {time.time() - startTime} seconds, {machineId} {database} ''', mId=machineId,db=database,tim=procTime,fm='state',level='Info')
        os.rmdir(f'runningFactory/{factory}_{machineId}_state')





except Exception as e:
    F.consoleLog('error while crating state tables', e, mId=machineId, db=database,tim=procTime,err=True,fm='state',level='Error')
    traceback.print_exc()

finally:
    # disconnect from database and socket
    S.disConnectSocket(socket)
    engineLoad.dispose()
    localDb.dispose()
