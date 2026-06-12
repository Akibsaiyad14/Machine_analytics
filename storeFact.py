'''
storeFact: Containe function definations that can be used to store final table to database
'''

import datetime as dt
import ast
import time
import os
import math
import faulthandler
from datetime import datetime
from sqlalchemy import create_engine
from dateutil.parser import parse
import pandas as pd
from v3code.confige import main as C
from v3code import functions as F
from v3code.DBhelper import main as D
from v3code.socketHelper import main as S
faulthandler.enable()



# startTime = time.time() #To track execution time of script


def applyTransformer(graphData, machineId,procTime ,machineTable, lookupTable, jobForThisMachine, engineSource,database):
    ''' Apply transformer to graph data for a specific machine.

        Parameters:
        - graphData (DataFrame): DataFrame containing graph data for the machine.
        - machineId : The unique identifier of the machine.
        - procTime (Datetime): The processing time for the transformation.
        - machineTable (DataFrame): The table containing machine information.
        - lookupTable (DataFrame): The lookup table for additional information.
        - jobForThisMachine (list): List of jobs for the specific machine.
        - engineSource :  engine for the source database.
        - database (str): The database identifier.

        Returns:
        - tuple: A tuple containing the transformed graph data (DataFrame) and a summary of applied transformations.
'''
    F.consoleLog('$$$' * 5, ' applying transormer on machine id ', machineId, '$$$' * 5, mId= machineId, db=database,tim=procTime,fm='storFact',level='Info')
    graphData['colourBeforTransform'] = graphData["detectedColour"]


    def transformerApplication(cond, rowTime, rowColour,rowDate, rowHour,toDate, fromDate, transformerDictor,colourNew, start=1, end=1, removeDur=0,  hourRange=list(range(0,24))  ):
        '''Apply transformer conditions to a color value.

            Parameters:
            - cond (int): The condition type (0, 1, or 2).
            - rowTime : The time value for the row.
            - rowColour (str): The color value for the row.
            - rowDate (datetime): The date value for the row.
            - rowHour : The hour value for the row.
            - toDate (datetime): The end date for the transformation.
            - fromDate (datetime): The start date for the transformation.
            - transformerDictor (list): List of transformer conditions.
            - colourNew (str): The new color value.
            - start : Start value for the duration condition (default is 1).
            - end : End value for the duration condition (default is 1).
            - removeDur : Duration value to be removed (default is 0).
            - hourRange (list): List of hours to consider for the transformation (default is a range from 0 to 23).

            Returns:
            - str: The transformed color value.

        '''
        rowHour=int(rowHour)
        transformerDictor = [sorted(str.lower(i).split(' ')) for i in transformerDictor]

        if sorted(rowColour.split(' ')) not in transformerDictor:
            return rowColour

        dateWithHour  = dt.datetime.combine(rowDate, dt.time(rowHour,0))
        if (dateWithHour<=toDate ) and (dateWithHour >=fromDate) :
            if rowHour in hourRange:
                if cond==0:
                    if rowTime < removeDur:
                        return colourNew
                if cond==1:
                    if rowTime > removeDur:
                        return colourNew

                if cond==2:
                    if start < rowTime < end :
                        return colourNew
        return rowColour

    totalTransformer = 0
    tSummery = []
    for data in jobForThisMachine:
        try:
            transformer = data['stage']
            transformer = transformer.replace("None,", '')
            for transformerData in ast.literal_eval(transformer):
                if transformerData["type"]!="transformer":
                    continue
                colourToTransform = transformerData['Statetoremove']
                colourNew = str.lower(transformerData['changeTo'][0])

                fromDate = parse(transformerData['from']).date()
                toDate = parse(transformerData['to']).date()

                fromHour = int(transformerData['FromTime'][:2])
                toHour = int(transformerData['ToTime'][:2])

                fromDate = datetime(year=fromDate.year, month=fromDate.month, day=fromDate.day, hour=fromHour, minute=0, second=0)#fromHour
                if toHour==24:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=23, minute=59, second=0)#toHour,
                else:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=toHour, minute=0, second=0)#toHour,

                try:
                    between1 = int(transformerData['between1'][:2])
                except Exception as _:
                    between1 = 0

                try:
                    between2 = int(transformerData['between2'][:2])
                except Exception as _:
                    between2 = 23

                if between1>between2:
                    hourRange = list(range(between1, 24))
                    hourRange.extend(list(range(0,between2)))

                else:
                    hourRange = list(range(between1, between2))
                tSummery.append({'change':colourToTransform,
                'changeTo':colourNew,
                                'fromDate':str(fromDate),
                                'toDate':str(toDate),
                                'condition' : int(transformerData['durationCond'])})  

                F.consoleLog('change all ',colourToTransform , 'between',fromDate,'hour',fromHour,  'to',toDate,'hour',toHour,'hour range ', hourRange, 'to '+str(colourNew),
                mId=machineId, db=database,tim=procTime,fm='storFact',level='Info' )
                durationCond = int(transformerData['durationCond'])



                if durationCond == 2:
                    durstart = int(transformerData['Durstart'])
                    durend = int(transformerData['Durend'])
                    graphData["detectedColour"] = graphData.apply(
                        lambda x: transformerApplication(durationCond, x["duration"],x["detectedColour"],x["date"],x["hour"],
                        toDate, fromDate, colourToTransform,colourNew, start=durstart, end=durend,hourRange=hourRange ), axis=1)
                else:
                    removeDur = int(transformerData['duration'])
                    graphData["detectedColour"] = graphData.apply(
                        lambda x: transformerApplication(durationCond, x["duration"],x["detectedColour"],x["date"],x["hour"],
                        toDate, fromDate, colourToTransform,colourNew, removeDur=removeDur,hourRange=hourRange ), axis=1)

                totalTransformer=totalTransformer+1
        except Exception as e:
            tSummery.append({'error':str(e)})
            F.consoleLog('machine not configered', e, mId=machineId, db=engineSource.url.database,tim=procTime,fm='storFact',level='Error')
            continue

    if totalTransformer!=0:
        stateDict, allColourCols, stateIdToState, colourColsBeta = F.extrachtDataFromLut(machineId,database, machineTable, lookupTable, procTime)
        F.addStateAndStateIdOnly(graphData, allColourCols, colourColsBeta, stateDict,machineId,stateIdToState , colorCol = 'detectedColour')


    F.consoleLog('$$$' * 5, ' applyed Transformer Done ', '$$$' * 5, mId=machineId, db=database,tim=procTime,fm='storFact',level='Info')
    return graphData, tSummery


def applyStateTransformer(graphData, machineId,procTime , jobForThisMachine, engineSource,database):
    ''' Apply state transformer to graph data for a specific machine.

        Parameters:
        - graphData (DataFrame): DataFrame containing graph data for the machine.
        - machineId : The unique identifier of the machine.
        - procTime (Datetime): The processing time for the transformation.
        - jobForThisMachine (list): List of jobs for the specific machine.
        - engineSource : engine for the source database.
        - database (str): The database identifier.

        Returns:
        - tuple: A tuple containing the transformed graph data (DataFrame) and a summary of applied state transformations.
 '''
    F.consoleLog('$$$' * 5, ' applying State Transformer on machine id ', machineId, '$$$' * 5,
    mId= machineId, db=database,tim=procTime,fm='storFact',level='Info')

    def stateTransformerApplication(rowState,rowProState ,rowDate, rowHour,toDate, fromDate, proState,fromproState, hourRange=list(range(0,24))  ):
        ''' Apply state transformer conditions to state values.

            Parameters:
            - rowState (str): The current state value for the row.
            - rowProState (str): The current production state value for the row.
            - rowDate (datetime.date): The date value for the row.
            - rowHour (int): The hour value for the row.
            - toDate (datetime.datetime): The end date for the transformation.
            - fromDate (datetime.datetime): The start date for the transformation.
            - proState (str): The new production state value.
            - fromproState (str): The old production state value to be replaced.
            - hourRange (list): List of hours to consider for the transformation (default is a range from 0 to 23).

            Returns:
            - pd.Series: A Pandas Series containing updated state and production state values.

        '''
        updatedRowState = rowState
        updatedRowproState = rowProState
        # for removeColorDict in transformerDictor:
        rowHour=int(rowHour)
        dateWithHour  = dt.datetime.combine(rowDate, dt.time(rowHour,0))

        if (dateWithHour<=toDate ) and (dateWithHour >=fromDate) :
            if rowHour in hourRange:
                # if production state is any of as same as row state
                if fromproState in(rowProState, 'Any'):
                    updatedRowproState = proState

        return pd.Series([updatedRowState, updatedRowproState])

    totalTransformer = 0
    stSummery = []
    for data in jobForThisMachine:
        try:
            transformer = data['stage']
            transformer = transformer.replace("None,", '')
            for transformerData in ast.literal_eval(transformer):
                if transformerData["type"]!="stateTransformer":
                    continue

                proState = transformerData['proState'][0]
                proState = C.PROSTATETOCODE[proState]

                fromproState = transformerData['FromproState'][0]
                fromproState = C.PROSTATETOCODE[fromproState]


                fromDate = parse(transformerData['from']).date()
                toDate = parse(transformerData['to']).date()

                fromHour = int(transformerData['FromTime'][:2])
                toHour = int(transformerData['ToTime'][:2])

                fromDate = datetime(year=fromDate.year, month=fromDate.month, day=fromDate.day, hour=fromHour, minute=0, second=0)#fromHour
                if toHour==24:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=23, minute=59, second=0)#toHour,
                else:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=toHour, minute=0, second=0)#toHour,

                try:
                    between1 = int(transformerData['between1'][:2])
                except Exception as _:
                    between1 = 0

                try:
                    between2 = int(transformerData['between2'][:2])
                except Exception as _:
                    between2 = 23

                if between1>between2:
                    hourRange = list(range(between1, 24))
                    hourRange.extend(list(range(0,between2)))

                else:
                    hourRange = list(range(between1, between2))
                stSummery.append({'change':str(transformerData['FromproState'][0]) ,
                                    'changeTo':str(transformerData['proState'][0]),
                                    'fromDate':str(fromDate),'toDate':str(toDate),})  

                F.consoleLog('change all ',str(transformerData['FromproState'][0])  , 'between',fromDate,
                'hour',fromHour,  'to',toDate,'hour','hour range ', hourRange,
                 'to '+str(transformerData['proState'][0]), mId= machineId , 
                 db=engineSource.url.database,fm='storFact',level='Info')


                graphData[["state","machineStatus"]] = graphData.apply(lambda x: stateTransformerApplication( x["state"],x["machineStatus"],x["date"],x["hour"],toDate, fromDate, proState,fromproState,hourRange=hourRange ), axis=1)

                totalTransformer=totalTransformer+1
        except Exception as e:
            stSummery.append({'error':str(e)})
            F.consoleLog('machine not configered', e, mId=machineId,db=engineSource.url.database,tim=procTime,fm='storFact',level='Error')
            continue


    F.consoleLog('$$$' * 5, ' applyed Transformer Done ', '$$$' * 5, mId= machineId,db=database,tim=procTime,fm='storFact',level='Info')
    return graphData, stSummery


def applyStateTransformerDashbord(graphData, machineId,procTime ,jobForThisMachine, engineSource,database):
    ''' Apply state transformer to graph data for a specific machine.

        Parameters:
        - graphData (DataFrame): DataFrame containing graph data for the machine.
        - machineId : The unique identifier of the machine.
        - procTime : The processing time for the transformation.
        - jobForThisMachine (list): List of jobs for the specific machine.
        - engineSource : engine for the source database.
        - database (str): The database identifier.

        Returns:
        - tuple: A tuple containing the transformed graph data (pd.DataFrame) and a summary of applied state transformations.
 
    '''
    F.consoleLog(' applying State Transformer on machine id ', mId=machineId,db=database,tim=procTime,fm='storFact',level='Info')

    def stateTransformerApplication(rowState,rowProState, rowDate, rowHour,toDate, fromDate, proState,fromproState, hourRange=list(range(0,24))  ):
        ''' Apply state transformer conditions to state values.

            Parameters:
            - rowState : The current state value for the row.
            - rowProState : The current production state value for the row.
            - rowDate (datetime): The date value for the row.
            - rowHour : The hour value for the row.
            - toDate (datetime): The end date for the transformation.
            - fromDate (datetime): The start date for the transformation.
            - proState : The new production state value.
            - fromproState : The old production state value to be replaced.
            - hourRange (list): List of hours to consider for the transformation (default is a range from 0 to 23).

            Returns:
            - pd.Series: A Pandas Series containing updated state and production state values.
'''
        updatedRowState = rowState
        updatedRowproState = rowProState
        # for removeColorDict in transformerDictor:
        rowHour=int(rowHour)
        dateWithHour  = dt.datetime.combine(rowDate, dt.time(rowHour,0))

        if (dateWithHour<=toDate ) and (dateWithHour >=fromDate) :
            if rowHour in hourRange:
                # if production state is any of as same as row state
                if fromproState in (rowProState, 'Any'):
                    updatedRowproState = proState

        return pd.Series([updatedRowState, updatedRowproState])
        # return pd.Series([rowState, rowProState])

    stSummery = []
    for data in jobForThisMachine:
        try:
            proState = data['transformTo']
            fromproState =  data['transformFrom']
            between1 = int(data['betweenStartTime'])
            between2 = int(data['betweenEndTime'])
            fromDate = data['timeRangeStartTime']
            toDate = data['timeRangeEndTime']


            if between1>between2:
                hourRange = list(range(between1, 24))
                hourRange.extend(list(range(0,between2)))

            else:
                hourRange = list(range(between1, between2))

            # stSummery.append({'change':str(transformerData['FromproState'][0]) ,
            #                     'changeTo':str(transformerData['proState'][0]),
            #                     'fromDate':str(fromDate),'toDate':str(toDate),})
            # F.consoleLog('change all ',str(transformerData['FromproState'][0])  , 'between',fromDate,'hour',fromHour,  'to',toDate,'hour','hour range ', hourRange, 'to '+str(transformerData['proState'][0]) )
            F.consoleLog('change all ',fromproState ,'to ',proState, 'between',fromDate,  'to',toDate,'and hour range ', hourRange , mId= machineId,db=engineSource.url.database,tim=procTime,fm='storFact',level='Info')


            graphData[["state","machineStatus"]] = graphData.apply(lambda x: stateTransformerApplication( x["state"],x["machineStatus"],x["date"],x["hour"],toDate, fromDate, proState,fromproState,hourRange=hourRange ), axis=1)

        except Exception as e:
            stSummery.append({'error':str(e)})
            F.consoleLog('Fail to apply transformer ', e, mId=machineId,db=engineSource.url.database,tim=procTime,fm='storFact',level='Error')
            continue


    F.consoleLog(' applyed Transformer Done ', mId= machineId,db=engineSource.url.database,tim=procTime,fm='storFact',level='Info')
    return graphData, stSummery

def createAPITable(machineId,procTime ,engineLoad,isCustom, factoryData,database ):
    '''
    Create and update the analyticsGraphDataApi table with aggregated data for a specific machine.

        Parameters:
        - machineId : The unique identifier of the machine.
        - procTime (Datetime): The processing time for the operation.
        - engineLoad :engine for the load database.
        - isCustom : A flag indicating whether custom factory data is used.
        - factoryData (list): List of factory data.
        - database (str): The database identifier.

        The function performs the following tasks:
        1. Retrieves the last date from the analyticsGraphDataApi table for the specified machine.
        2. Deletes records from the analyticsGraphDataApi table based on the last date.
        3. Processes the analyticsGraphData table to calculate aggregated data for the machine.
        4. Stores the aggregated data in the analyticsGraphDataApi table.

        Note: The function may update existing records in the analyticsGraphDataApi table if data for a specific date already exists.

        Returns:
        - None
    
        # A query To create a table when new factory is created

    DROP TABLE `r_nytt_factory5`.`analyticsGraphDataApi`;


    CREATE TABLE `r_nytt_factory5`.`analyticsGraphDataApi` (
        `id` int(11) NOT NULL AUTO_INCREMENT,
        `machineId` int(11) DEFAULT NULL,
        `date` datetime DEFAULT NULL,
        `productionTime` float DEFAULT NULL,
        `setupTimeHr` float DEFAULT NULL,
        `noProductionTimeHr` float DEFAULT NULL,
        `runningTime` float DEFAULT NULL,
        `waitingTime` float DEFAULT NULL,
        `stopTime` float DEFAULT NULL,
        `offTime` float DEFAULT NULL,
        `nodataTime` float DEFAULT NULL,

        PRIMARY KEY (`id`),
        UNIQUE KEY `id_UNIQUE` (`id`)
    ) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8;
    '''
    apiStartTime = time.time()
    lastDateInApiTable = D.readTableFromDb(engineLoad, queryString=f'''SELECT `date` FROM analyticsGraphDataApi where machineId={machineId} ORDER BY date desc limit 1''')
    analyticsGraphDataApi = []


    if isinstance(lastDateInApiTable, str):
        lastDateInApiTable = datetime(year=2000, month=1, day=1, hour=0, minute=0, second=0)

    else:
        if lastDateInApiTable.empty:
            lastDateInApiTable = datetime(year=2000, month=1, day=1, hour=0, minute=0, second=0)

        else:
            F.consoleLog(f''' delete from analyticsGraphDataApi where date = '{lastDateInApiTable.iloc[0,0]}'  and machineId={machineId} ''', mId= machineId,db=database,tim=procTime,fm='storFact',level='Info')
            D.runQuery(engineLoad, [f''' delete from analyticsGraphDataApi where date = '{lastDateInApiTable.iloc[0,0]}'  and machineId={machineId} '''])
            lastDateInApiTable['date'] = pd.to_datetime(lastDateInApiTable['date'])
            lastDateInApiTable['date'] = lastDateInApiTable.date + pd.Timedelta(days=-1)
            D.runQuery(engineLoad, [f''' delete from analyticsGraphDataApi where date = '{lastDateInApiTable.iloc[0,0]}'  and machineId={machineId} '''])
            lastDateInApiTable['date'] = lastDateInApiTable['date'].dt.strftime('%Y-%m-%d %H:%M:%S')
            lastDateInApiTable = lastDateInApiTable.iloc[0,0]
    F.consoleLog('lastDateInApiTable ',lastDateInApiTable, mId=machineId,db=database,tim=procTime,fm='storFact',level='Info')
    apiTable = D.readTableFromDb(engineLoad, queryString=f''' SELECT * FROM analyticsGraphData where machineId={machineId} and `date`>='{lastDateInApiTable}';''')
    count = 0
    for date,dateData in apiTable.groupby('date'):
        if isCustom:
            start = date.replace(hour=int(factoryData[0]['factoryStartTime']), minute = 0, second=0)
            end = (date+dt.timedelta(days=1)).replace(hour=int(factoryData[0]['factoryEndTime'])-1, minute = 0, second=0)
            dateData = apiTable[(apiTable['dateHour']>=start )& (apiTable['dateHour']<= end) ]
            F.consoleLog(f'custom factory date{date} strattime {start} end time {end} ', mId=machineId,db=database,tim=procTime,fm='storFact',level='Info')

        productionData = dateData[dateData['machineStatus']=='0']
        productionTime = productionData['duration'].sum()
        setappTime = dateData[dateData['machineStatus']=='1']['duration'].sum()
        noProductionTime = dateData[dateData['machineStatus']=='2']['duration'].sum()

        runningTime = productionData[productionData['state']=='running']['duration'].sum()
        waitingTime = productionData[productionData['state']=='waiting']['duration'].sum()
        stopTime = productionData[productionData['state']=='stopped']['duration'].sum()
        offTime = productionData[productionData['state']=='off']['duration'].sum()
        nodataTime = productionData[productionData['state']=='nodet']['duration'].sum()

        setappTime = round((setappTime/3600),6)
        noProductionTime = round((noProductionTime/3600),6)


        analyticsGraphDataApi.append({
                "machineId":machineId,
                "date":date,
                "productionTime":productionTime,
                "setupTimeHr":setappTime,
                "noProductionTimeHr":noProductionTime,


                # "running":runningPer,
                # "waiting":waitingPer,
                # "stop":stopPer,
                # "off":offPer,
                # "nodata":nodataPer,

                "runningTime":runningTime,
                "waitingTime":waitingTime,
                "stopTime":stopTime,
                "offTime":offTime,
                "nodataTime":nodataTime,
        })
        count = count+1
        # if count >50:
        #     break
    analyticsGraphDataApi = pd.DataFrame(analyticsGraphDataApi)
    D.storeTableToDb(analyticsGraphDataApi, 'analyticsGraphDataApi', engineLoad, chunksize=10000, ifExists='append')
    F.consoleLog('taken ', time.time()-apiStartTime, 'for 50 loop',  machineId,  mId=machineId,db=database,tim=procTime,fm='storFact',level='Info')

def calculateMtIoparts(machineId,procTime ,machineType, startTime, endTime, engine, database):
    '''  Calculate the number of parts produced for a given machine within a specified time range.

        Parameters:
        - machineId : The unique identifier of the machine.
        - procTime : The processing time for the operation.
        - machineType : The type of the machine.
        - startTime (datetime): The start time of the calculation period.
        - endTime (datetime): The end time of the calculation period.
        - engine :engine for the database.
        - database (str): The database identifier.

        Returns:
        - int: The total number of parts produced by the machine within the specified time range.

        The function calculates the total number of parts produced by the machine within the specified time range,
        considering different machine types ('2' and '4'). It retrieves data from the machineStatusLog or virtualMachineLog
        table based on the machine type, and then counts the number of parts produced during production time.

        Note: The function assumes that the Partcount or parts column is used to indicate the production of a part.

        Raises:
        - None
'''
    partCount = 0
    if machineType == '2':

        # Get all production and  no-production time
        machineStatusLogData = D.readTableFromDb(engine, queryString=f'''
                        (SELECT * FROM machineStatusLog where machineId = {machineId} and originalTime between  '{startTime}' and '{endTime}' )
                            union 
                        (SELECT * FROM machineStatusLog where machineId = {machineId} and originalTime <  '{startTime}' order by originalTime desc limit 1)
                        ''')
        machineStatusLogData = machineStatusLogData.sort_values(['originalTime'], ascending=[True])
        machineStatusLogData['endTime'] = machineStatusLogData['originalTime'].shift(-1)
        # F.consoleLog('machineStatus Log are ', machineStatusLogData,  mId=machineId,db=database,tim=procTime)

        if machineStatusLogData.empty:
            F.consoleLog('there is no entry in status log ','machineId', machineId , mId= machineId, db=database,tim=procTime,fm='storFact',level='Info')
            query = f'''SELECT originalTime, Partcount FROM mtConnect where machineId = {machineId}  and Partcount= '1' and `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}' '''
            qResult = D.readTableFromDb(engine, queryString=query)
            partCount = partCount+len(qResult)


        for i in range(len(machineStatusLogData)):
            row = machineStatusLogData.iloc[i]
            if row['machineStatus']=='0': #if production time
                # print(row['machineStatus']=='0')
                # print(row['originalTime'])
                if type(row['endTime']) == pd._libs.tslibs.nattype.NaTType:
                    query = f'''SELECT originalTime, Partcount FROM mtConnect where machineId = {machineId}  \
and Partcount= '1' and `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}'  and `originalTime`> '{row['originalTime']}' '''
                else:
                    query = f'''SELECT originalTime, Partcount FROM mtConnect where machineId = {machineId}  \
and Partcount= '1' and `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}'  and `originalTime`> '{row['originalTime']}' and `originalTime`< '{row['endTime']}' '''
                # F.consoleLog(query,mId=machineId, db=database,tim=procTime)
                qResult = D.readTableFromDb(engine, queryString=query)
                partCount = partCount+len(qResult)


        F.consoleLog('partToday ' , partCount, 'machineId', machineId, mId= machineId, db=database,tim=procTime,fm='storFact',level='Info')

    if machineType =='4':

        # Get all production and  no-production time
        machineStatusLogData = D.readTableFromDb(engine, queryString=f'''
                        (SELECT * FROM machineStatusLog where machineId = {machineId} and originalTime between  '{startTime}' and '{endTime}' )
                            union 
                        (SELECT * FROM machineStatusLog where machineId = {machineId} and originalTime <  '{startTime}' order by originalTime desc limit 1)
                        ''')
        machineStatusLogData = machineStatusLogData.sort_values(['originalTime'], ascending=[True])
        machineStatusLogData['endTime'] = machineStatusLogData['originalTime'].shift(-1)
        # F.consoleLog('machineStatus Log are ', machineStatusLogData, mId= machineId ,db = database,tim=procTime)

        if machineStatusLogData.empty:
            F.consoleLog('there is no entry in status log ','machineId', machineId , mId= machineId, db=database,tim=procTime,fm='storFact',level='Info')
            query = f'''SELECT * FROM virtualMachineLog where machineId = {machineId} and parts = '1' and  `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}' '''
            qResult = D.readTableFromDb(engine, queryString=query)
            partCount = partCount+len(qResult)


        for i in range(len(machineStatusLogData)):
            row = machineStatusLogData.iloc[i]
            if row['machineStatus']=='0': #if production time
                if type(row['endTime']) == pd._libs.tslibs.nattype.NaTType:
                    query = f'''SELECT * FROM virtualMachineLog where machineId = {machineId} and parts = '1' and  `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}' and `originalTime`> '{row['originalTime']}' '''
                else:
                    query = f'''SELECT * FROM virtualMachineLog where machineId = {machineId} and parts = '1' and  \
`originalTime`>= '{startTime}' and  `originalTime`< '{endTime}' and `originalTime`> \
'{row['originalTime']}' and `originalTime`< '{row['endTime']}' '''
                # if database=='r_nytt_factory2' and machineId in [7,16,18]:
                #     query = f'''SELECT * FROM virtualMachineLog where machineId = {machineId+1}
                #  and parts = '1' and  `originalTime`>= '{startTime}' and  `originalTime`< '{endTime}'
                #  and `originalTime`> '{row['originalTime']}' and `originalTime`< '{row['endTime']}' '''

                # F.consoleLog(query, mId= machineId, db=database,tim=procTime)
                qResult = D.readTableFromDb(engine, queryString=query)
                partCount = partCount+len(qResult)


        F.consoleLog('partToday ' , partCount, 'machineId', machineId, database, mId=machineId, db=database,tim=procTime,fm='storFact',level='Info')
    return partCount

def createDashboardTables(database,procTime,machineIds,machineTable, engineLoad,factoryTable):
    ''' Create tables for the dashboard visualization.

        Parameters:
        - database : The database identifier.
        - procTime (datetime): The processing time for the operation.
        - machineIds : List of machine identifiers.
        - machineTable (DataFrame): DataFrame containing machine information.
        - engineLoad :engine for the database.
        - factoryTable (DataFrame): DataFrame containing factory information.

        Returns:
        - None

        The function creates tables for the dashboard visualization, which includes calculating running percentages
        and the number of parts made today for each machine. It retrieves relevant data from the analyticsGraphData,
        mtConnect, or virtualMachineLog tables based on the machine type.

        Note: The function assumes specific columns and data structures in the mentioned tables for calculations.

'''
    try:
    # if True:
        factoryTable = factoryTable.to_dict('records')
        # facId = int(re.findall(r'\d+', database)[0])
        factoryData = list(filter(lambda x:x['factoryId']==int(database[14:]),factoryTable))
        # Creating tables for vizualizer
        # if database=='r_nytt_factory1' or database=='r_nytt_factory2' :
        # widget2= []
        todayDate = procTime.date()
        tomorrowDate = todayDate+dt.timedelta(days=1)
        for machineId in machineIds:
            # machineName = machineIdToName[machineId]
            machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
            # if machineType== '2':
            print('factoryData', factoryData)
            if factoryData[0]['factoryTimeFlag'] =='custom':
                factTable1 = D.readTableFromDb(engineLoad, queryString=f''' SELECT duration,state,dateHour  FROM analyticsGraphData where machineId = {machineId} and  \
`dateHour`>= '{todayDate} 0{factoryData[0]['factoryStartTime']}:00:00' and  `dateHour`< '{tomorrowDate} 0{factoryData[0]['factoryEndTime']}:00:00' and machineStatus='0'; ''')
            else:
                factTable1 = D.readTableFromDb(engineLoad, queryString=f''' SELECT duration,state,dateHour  \
FROM analyticsGraphData where machineId = {machineId} and dateHour between '{todayDate} 00:00:00' and \
'{tomorrowDate} 00:00:00' and machineStatus='0'; ''')

            runningTime = factTable1[factTable1['state']=='running'].duration.sum()
            productionTime = factTable1.duration.sum()

            if productionTime!=0:
                runningPer = round((runningTime/productionTime)*100, 1)
            else:
                runningPer = 0
            if machineType== '3': #no stacklight
                runningPer = round((runningTime/86400)*100, 1)




            partMadeToday = 0
            if machineType== '2': #mt connect
                factoryStartTime = f"{todayDate} 0{factoryData[0]['factoryStartTime']}:00:00"
                factoryEndTime = f"{tomorrowDate} 0{factoryData[0]['factoryEndTime']}:00:00"


                if factoryData[0]['factoryTimeFlag'] =='custom':
                    partMadeToday =calculateMtIoparts(machineId,procTime ,machineType,factoryStartTime,factoryEndTime,engineLoad,database )
                else:
                    proctiTimeFormated = procTime.strftime("%Y-%m-%d %H:%M:%S")
                    partMadeToday = calculateMtIoparts(machineId,procTime ,machineType,f"{todayDate} 00:00:00",proctiTimeFormated,engineLoad,database )

            elif machineType== '4': # process io machine
                if factoryData[0]['factoryTimeFlag'] =='custom':
                    factoryStartTime = f"{todayDate} 0{factoryData[0]['factoryStartTime']}:00:00"
                    factoryEndTime = f"{tomorrowDate} 0{factoryData[0]['factoryEndTime']}:00:00"
                    partMadeToday = calculateMtIoparts(machineId,procTime ,machineType,factoryStartTime,factoryEndTime,engineLoad,database )
                    # if database=='r_nytt_factory2':
                    #     if machineId in [7,16,18]:
                    #         partMadeToday = D.readTableFromDb(engineLoad,
                    # queryString=f'''SELECT * FROM virtualMachineLog where machineId =
                    # {machineId+1} and parts = '1' and originalTime between '{todayDate}
                    # 0{factoryData[0]['factoryStartTime']}:00:00' and '{tomorrowDate}
                    # 0{factoryData[0]['factoryEndTime']}:00:00' ''')
                else:
                    proctiTimeFormated = procTime.strftime("%Y-%m-%d %H:%M:%S")
                    partMadeToday = calculateMtIoparts(machineId,procTime ,machineType,f"{todayDate} 00:00:00",proctiTimeFormated,engineLoad,database )

            else:
                if factoryData[0]['factoryTimeFlag'] =='custom':
                    partMadeToday = D.readTableFromDb(engineLoad,
                    queryString=f'''SELECT dayPartsProduce,dateHour FROM {machineId}partsLogAnalytics where \
`dateHour`>= '{todayDate} 0{factoryData[0]['factoryStartTime']}:00:00' and  `dateHour`< '{tomorrowDate} 0{factoryData[0]['factoryEndTime']}:00:00' ''')
                else:
                    partMadeToday = D.readTableFromDb(engineLoad, queryString=f'''SELECT dayPartsProduce,dateHour FROM {machineId}partsLogAnalytics where dateHour between '{todayDate} 00:00:00' and '{tomorrowDate} 00:00:00' ''')
                if isinstance(partMadeToday,str):
                    partMadeToday = 0
                else:
                    partMadeToday = math.floor(partMadeToday['dayPartsProduce'].sum())




            # widget2.append({'machineId':machineId, 'runningPercentage':runningPer, 'partsMadeToday':partMadeToday})
            # if database=='r_nytt_factory2' and machineId in [8,17,19] :
            #     D.runQuery(engineLoad,[f''' UPDATE `partcountRunningToday` SET `partsMadeToday` = '{partMadeToday}' WHERE (`machineId` = '{machineId-1}');'''])
            D.runQuery(engineLoad,[f''' REPLACE partcountRunningToday set machineId='{machineId}', runningPercentage={runningPer}, partsMadeToday ={partMadeToday}'''])
            createAPITable(machineId,procTime ,engineLoad,factoryData[0]['factoryTimeFlag'] =='custom', factoryData,database )

        # widget2 = pd.DataFrame(widget2)
        # widget2.index = widget2.index+1
        # widget2.index.name = 'id'
        # D.storeTableToDb(widget2, 'partcountRunningToday', engineLoad, chunksize=10000)
        # D.runQuery(engineLoad,[''' ALTER TABLE `partcountRunningToday` CHANGE COLUMN `machineId`
        #  `machineId` INT(10) UNSIGNED NOT NULL ,CHANGE COLUMN `runningPercentage`
        # `runningPercentage` FLOAT NULL DEFAULT NULL ,CHANGE COLUMN `partsMadeToday`
        #  `partsMadeToday` INT(10) NULL DEFAULT NULL ,ADD PRIMARY KEY (`machineId`);'''])
    except Exception as e:
        F.consoleLog('error while creating table for visualizer ', e, mId=machineId, db=database,tim=procTime,err=True,fm='storFact',level='Error')

def createVirtualMachinesTablesLive(database,procTime,machineIds,machineIdToName,machineTable, engineLoad,factoryTable):
    ''' Create table named visualizerOverviewData1 for factory1 only.

        Parameters:
        - database : The database identifier.
        - procTime (datetime): The processing time for the operation.
        - machineIds: List of machine identifiers.
        - machineIdToName (dict): Dictionary mapping machine IDs to their names.
        - machineTable (DataFrame): DataFrame containing machine information.
        - engineLoad :engine for the database.
        - factoryTable (DataFrame): DataFrame containing factory information.

        Returns:
        - None 

        The function creates a table named visualizerOverviewData1 for factory1 only. It calculates running percentages
        and the number of parts made today for each machine based on specific conditions and updates or inserts data into
        the visualizerOverviewData1 table.

        Note: The function assumes specific columns and data structures in the mentioned tables for calculations.

    '''
    try:
        factoryTable = factoryTable.to_dict('records')
        # facId = int(re.findall(r'\d+', database)[0])
        factoryData = list(filter(lambda x:x['factoryId']==int(database[14:]),factoryTable))
        # Creating tables for vizualizer
        if database=='r_nytt_factory1':
            # widget2= []
            todayDate = procTime.date()
            tomorrowDate = todayDate+dt.timedelta(days=1)
            for machineId in machineIds:
                machineName = machineIdToName[machineId]
                machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
                if machineType== '2':
                    if factoryData[0]['factoryTimeFlag'] =='custom':
                        factTable1 = D.readTableFromDb(engineLoad,
                        queryString=f''' SELECT duration,state,dateHour  \
FROM analyticsGraphData where machineId = {machineId} and dateHour between \
'{todayDate} 0{factoryData[0]['factoryStartTime']}:00:00' and '{tomorrowDate} \
0{factoryData[0]['factoryEndTime']}:00:00' and machineStatus='0'; ''')
                    else:
                        factTable1 = D.readTableFromDb(engineLoad,
                        queryString=f''' SELECT duration,state,dateHour  \
FROM analyticsGraphData where machineId = {machineId} and dateHour between '{todayDate} 00:00:00' and \
'{tomorrowDate} 00:00:00' and machineStatus='0'; ''')
                    runningTime = factTable1[factTable1['state']=='running'].duration.sum()
                    productionTime = factTable1.duration.sum()

                    if productionTime!=0:
                        runningPer = int((runningTime/productionTime)*100)
                    else:
                        runningPer = 0
                    if factoryData[0]['factoryTimeFlag'] =='custom':
                        partMadeToday = calculateMtIoparts(machineId,procTime ,machineType,f'{todayDate} 0{factoryData[0]["factoryStartTime"]}:00:00',f'{tomorrowDate} 0{factoryData[0]["factoryEndTime"]}:00:00',engineLoad,database )
                    else:
                        partMadeToday = calculateMtIoparts(machineId,procTime ,machineType,f'{todayDate} 00:00:00',f'{tomorrowDate} 00:00:00',engineLoad,database )

                    # partMadeToday = D.readTableFromDb(engineLoad,
                    # queryString=f'''SELECT originalTime, Partcount FROM mtConnect where
                    #  machineId = {machineId}  and Partcount= '1' and originalTime between
                    # '{todayDate} 06:00:00' and '{tomorrowDate} 06:00:00' ''')
                    # partMadeToday = len(partMadeToday)
                    ifCondData = D.readTableFromDb(engineLoad, queryString=f"SELECT * FROM visualizerOverviewData1 WHERE machineName = '{machineName}'")
                    if len(ifCondData)>=1:
                        D.runQuery(engineLoad,[f''' UPDATE visualizerOverviewData1 SET runningPercentage = {runningPer} , partsMadeToday = {partMadeToday}  WHERE machineName = '{machineName}';'''])
                    else:
                        D.runQuery(engineLoad,[f''' INSERT INTO `visualizerOverviewData1` (`machineName`, `runningPercentage`, `partsMadeToday`) VALUES ('{machineName}', {runningPer}, {partMadeToday});'''])


    except Exception as e:
        F.consoleLog('error while creating table for visualizer ', e, mId= machineId, db=database,tim=procTime,err=True,fm='storFact',level='Error')


def runprocess(factory, machineIsSpecified,procTime,  database):
    """
        Main function to store data in analytics graph data table.

        Parameters:
        - factory : The name of the factory.
        - machineIsSpecified (list or str): List of machine IDs or 'all' to specify which machines to process.
        - procTime (datetime): The timestamp indicating the processing time.
        - database (str): The name of the database.

        Returns:
        None

        Raises:
        Any exceptions that occur during the execution.

        This function performs the following tasks:
        1. Establishes connections to the local and main databases.
        2. Reads necessary tables from the databases.
        3. Processes and filters data based on specified conditions.
        4. Applies transformers and stores the resulting data in the analytics graph data table.
        5. Manages analytics status updates for each machine.
        6. Handles cleanup and disposal of resources.

        Note: The function logs relevant information and errors using the F.consoleLog method.

    """
    machineIsSpecified = [machineIsSpecified]
    socket = S.connectSocket()
    sourceIp = C.source_credentials[factory]['dbIp']
    engineLoad = D.connectLoad(factory)
    localDb=create_engine(f'sqlite:///Database/{sourceIp}_{database}_DB.db')
    loadMain = D.connectMainInLoad(factory)
    try:
        factoryTable = D.readTableFromDb(loadMain, tableName='factory')
        factoryTable = factoryTable[factoryTable['isDeleted']=='0']
        factoryTable = factoryTable[['factoryId','factoryTimeFlag','factoryStartTime','factoryEndTime' ]]



        # Reading tables
        loadTable = C.load_data[factory]['loadTable']
        machineTable = D.readTableFromDb(localDb, tableName=C.MACHINETABLENAME)
        machineIds = list(machineTable[machineTable[C.MCISDELETED]=='0'][C.MCMACHINEID].unique())
        lookupTable = D.readTableFromDb(localDb, queryString='SELECT * FROM ' + str(C.COLOURLOOKUPTABLENAME))
        machineIdToName = dict(zip(machineTable[C.MCMACHINEID],machineTable[C.MCMACHINENAME]))
        customMachineState = D.readTableFromDb(localDb, tableName='customMachineState')

        deletedMachines = list(machineTable[machineTable[C.MCISDELETED]=='1'][C.MCMACHINEID].unique())

        # if machine is deleted , delete data from data from database, copy of data will remain in local database
        # for id in deletedMachines:
        #     D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId={id}'])

        if procTime.hour == 9:
            # kill process of yesterday
            yesterday = (datetime.now()-dt.timedelta(days=1)).strftime("%b%d")
            F.consoleLog(f'''ps -ef | grep {yesterday} | grep python | grep runAnalytics.py'''+"  | awk '{print $2}' | xargs kill -9", db=database,tim=procTime,fm='storFact',level='Info')
            try:
                res = os.system(f'''ps -ef | grep {yesterday} | grep python | grep runAnalytics.py'''+"  | awk '{print $2}' | xargs kill -9")
                os.system(f'''ps -ef | grep {yesterday} | grep python | grep createStateTables.py'''+"  | awk '{print $2}' | xargs kill -9")
                F.consoleLog('kill process res ',res, db=database,fm='storFact',level='Info')
            except Exception as e:
                F.consoleLog(f'fail to run command kill {e}', db=database,tim=procTime,fm='storFact',level='Error')

        if procTime.hour == 0:
            if len(deletedMachines)==1:
                D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId={deletedMachines[0]}'])
            else:
                if len(deletedMachines)!=0:
                    D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId in {tuple(deletedMachines)}'])

            for machineIddeleted in deletedMachines:
                D.runQuery(f'''drop table if exists {machineIddeleted}machineRunnignWaitingTime,\
{machineIddeleted}partsLogAnalytics, {machineIddeleted}runningStateBetaDetectionLog,\
{machineIddeleted}setupTable, {machineIddeleted}stoppedStateBetalogWithState,\
{machineIddeleted}waitingStateBetalogWithState''')

        # D.runQuery(engineLoad, [f'TRUNCATE `{loadTable}`'])
        # D.runQuery(engineLoad, [f'ALTER TABLE `{loadTable}` DROP `No`;'])
        # D.runQuery(engineLoad, [f'ALTER TABLE `analyticsGraphData` ADD `dateHour` TIMESTAMP NOT NULL AFTER `machineGetDataType`;'])

        # D.runQuery(engineLoad, [f'ALTER TABLE `{loadTable}` CHANGE `No` `No` INT(20) NOT NULL AUTO_INCREMENT;'])
        if machineIsSpecified != ['all']:
            machineIds = [ int(i) for i in machineIsSpecified ]

        for machineId in machineIds:
            localMachineDb = create_engine(f'sqlite:///Database/{sourceIp}_{database}_{machineId}.db')

            machineName = machineIdToName[machineId]
            machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]

            mcFactTable = D.readTableFromDb(localMachineDb, tableName=f'{machineId}{loadTable}')
            if not F.isJobExistForMachine(factory,database ,machineName,machineId,customMachineState, procTime):
                # there is no job data are appended from runanalytics script
                continue

            if isinstance(mcFactTable,str):
                continue

            if mcFactTable.empty:
                continue
            F.consoleLog('creating fact table ',machineName, factory , mId=machineId, db=database,tim=procTime,fm='storFact',level='Info')
            jobForThisMachine = [job for job in C.job_data if job["factoryName"]==factory and machineName in job['source']]

            mcFactTable,_ = applyTransformer(mcFactTable, machineId,procTime ,machineTable, lookupTable, jobForThisMachine, localDb,database)
            mcFactTable,_ = applyStateTransformer(mcFactTable, machineId,procTime , jobForThisMachine, localDb,database)


            # query_ = f''' SELECT * FROM `customMachineState` WHERE `machineId` = {machineId} and isDelete='0' '''
            # cusState = D.readTableFromDb(engineLoad, queryString=query_)
            cusState = customMachineState[(customMachineState['machineId']==machineId) & (customMachineState['isDelete']=='0')]
            jobForThisMachine= []
            if not isinstance(cusState,str):
                jobForThisMachine = list(cusState.T.to_dict().values())


            mcFactTable,_ = applyStateTransformerDashbord(mcFactTable, machineId,procTime ,jobForThisMachine, engineLoad,database)
            mcFactTable['dateHour'] = pd.to_datetime(mcFactTable['date']) + pd.to_timedelta(mcFactTable['hour'].map(int), unit='h')

            mcFactTable = mcFactTable[['key', 'duration', C.HOURTABLEMCID, 'detectedColour', 'state', 'year', 'quarter', 'month', 'week', 'day', 'hour', 'date', 'machineStatus', 'weekday','dateHour']]
            mcFactTable['machineGetDataType'] = machineType
            # set analytics is running
            # D.runQuery(loadMain, [f'''REPLACE INTO `analyticsStatus` (`factoryId`,`machineId`,`type`,`status`) VALUES ({database[-1]}, {machineId}, 'analytics','1')'''])
            # facId = int(re.findall(r'\d+', database)[0])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":1  } )

            D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId={machineId}'])
            D.storeTableToDb(mcFactTable, loadTable, engineLoad, chunksize=10000, ifExists='append')

            # set analytics is completed
            # D.runQuery(loadMain, [f''' UPDATE `analyticsStatus` SET `status`='0' WHERE `factoryId`={database[-1]} and `machineId`={machineId} and `type` = 'analytics' '''])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":0  } )
            localMachineDb.dispose()


        try:
            createDashboardTables(database,procTime,machineIds,machineTable, engineLoad,factoryTable)
            # createVirtualMachinesTablesLive(database,procTime,machineIds,machineIdToName,machineTable, engineLoad,factoryTable)
        except Exception as e:
            F.consoleLog('error while calling create vertual machine table ', e, mId=machineId, db=database,tim=procTime,err=True,fm='storFact',level='Error')
        # F.consoleLog("created fact tables took "+ str(database) + " in "+ str(time.time() - startTime)+ ' seconds  ___', mId=machineId, db=database,tim=procTime,fm='storFact',level='Info')
    except Exception as e:
        F.consoleLog('error in storefact function ', e, mId= machineId, db=database,tim=procTime,err=True,fm='storFact',level='Info')
    finally:
        S.disConnectSocket(socket)
        loadMain.dispose()
        engineLoad.dispose()
        localDb.dispose()





def validateOutput(analyticsData):
    """
        Check analytics graph data table for completeness and anomalies.

        Parameters:
        - analyticsData (DataFrame): The analytics graph data to be validated.

        Returns:
        None

        This function examines the analytics graph data table for each machine and validates:
        1. Presence of all 24 hours in each date.
        2. Total duration of each hour, identifying durations less than 3600 seconds.
        3. Duration anomalies greater than 3600 seconds.

        The function prints relevant information for missing hours and abnormal durations.
        If an error occurs during validation, it is logged using the F.consoleLog method.

    """
    print('_'*10, ' In validation function ', '_'*10)
    try:
        print(analyticsData[C.HOURTABLEMCID].unique())
        for machineId in analyticsData[C.HOURTABLEMCID].unique():
            machinewiseHourtable = analyticsData[analyticsData[C.HOURTABLEMCID] == machineId]
            for i in machinewiseHourtable.groupby('date'):
                allHours = i[1].hour.unique()

                for k in range(0, 24):
                    if str(k) not in allHours:
                        print('id ', machineId, 'hour ', k, ' is missing in date ', i[0])

                for j in i[1].groupby('hour'):
                    if j[1].duration.sum() < 3600:
                        print()
                        print("SELECT * FROM `analytics_graph_data` WHERE `machine_id` = '"+ str(machineId)+ "' AND `hour` LIKE '"+str(j[0])+"' AND `date` = '"+str(i[0])+"' ORDER BY `key` ASC")
                        print('***** id ', machineId, ' total ', j[1].duration.sum(), ' ', i[0], ' hour ', j[0])

                    if j[1].duration.sum() > 3600:
                        print()
                        print("SELECT * FROM `analytics_graph_data` WHERE `machine_id` = '"+ str(machineId)+ "' AND `hour` LIKE '"+str(j[0])+"' AND `date` = '"+str(i[0])+"' ORDER BY `key` ASC")
                        print('***** id ', machineId, ' total ', j[1].duration.sum(), ' ', i[0], ' hour ', j[0])
    except Exception as e:
        F.consoleLog('Error in analytics velidation ', e, mId= machineId,fm='storFact',level='Error')
    print('_'*10, 'validation function completed ', '_'*10)
