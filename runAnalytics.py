'''
runAnalytics: execute analytics process on given factory
'''
try:
    import traceback
    from sqlalchemy import create_engine
    import time
    from v3code.confige import main as C
    from v3code.DBhelper import main as D
    from v3code import functions as F
    from v3code.ioTypeMachine import main as IO
    from v3code.mtConnectTypeMachine import main as MT
    from v3code.socketHelper import main as S
    from v3code.setAppTypeMachine import main as SA
    from v3code.timeZoneHelper import main as T
    from v3code.private_data import PYTHON_ENV
    from partAnalyitcs_test import functions_old as partFunctionsOld
    from storeFact import runprocess as storefacttableProcess
    import argparse
    import os
    import subprocess
    from multiprocessing import Process


except ImportError as e:
    print('Error while importing module', e)

startTime = time.time() #To track execution time of script
CONCURRENTPROCESS = 8 #decreased because of database locked error

def chunks(allJobs, concurrency):
    ''' Generate chunks of elements from the given array.

        Parameters:
        - allJobs (list): The input array containing elements to be chunked.
        - concurrency (int): The number of elements in each chunk.

        Yields:
        - list: A chunk of elements from the input array. 
        '''
    for i in range(0, len(allJobs), concurrency):
        yield allJobs[i:i + concurrency]


def runForOneMachine(mFactory, mDatabase, mMachineId,
                     mMachineTable,mLookupTable,
                     mGraphDataTable, mMachineIdToName,
                     mMachineDeleted, mProcTime,
                     mCustomMachineState, mMachineType,  mAnalyticsConfig,
                     mPartsFinish):
    '''Run analytics for one machine.

        Parameters:
        - mFactory : The factory identifier.
        - mDatabase (str): The database identifier.
        - mMachineId : The unique identifier of the machine.
        - mMachineTable (str): The table containing machine information.
        - mLookupTable (str): The lookup table for additional information.
        - mGraphDataTable (str): The table containing graph data.
        - mMachineIdToName (dict): Dictionary mapping machine IDs to names.
        - mMachineDeleted (list): List of deleted machine IDs.
        - mProcTime (float): The processing time for the analytics.
        - mCustomMachineState (dict): Custom machine state information.
        - mMachineType (str): The type of machine ('2', '4', etc.).
        - mAnalyticsConfig (dict): Configuration for analytics.
        - mPartsFinish (dict): Dictionary containing parts finish information.

        Returns:
        - int: Returns 0 if successful.'''
    mSourceIp = C.source_credentials[mFactory]['dbIp']
    mSocket = S.connectSocket()
    print('mSocket', mSocket, mDatabase, mMachineId)
    mEngineSource = D.connectSource(mFactory, mDatabase)
    mEngineLoad = D.connectLoad(mFactory)
    mLocalDb = create_engine(f'sqlite:///Database/{mSourceIp}_{mDatabase}_DB.db')
    mLocalMachineDb = create_engine(f'sqlite:///Database/{mSourceIp}_{mDatabase}_{mMachineId}.db')

    mLoadMain = D.connectMainInLoad(mFactory)
    F.consoleLog('connected to all ', mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main',level='Info')
    try:
    # if True:
        waitTime = 30
        totalWait = 0
        # create a folder to indicate the process is running / if the process is running don't process
        while os.path.exists(f'runningFactory/{mFactory}_{mMachineId}'):
            F.consoleLog(f'previous process is running on factory {mFactory}_{mMachineId} waiting 1 sec total waittime {totalWait}', mId=mMachineId, db=mDatabase,tim=mProcTime,err=False,fm='main',level='Warning')
            time.sleep(2)
            totalWait=totalWait+2
            if totalWait>waitTime:
                break
        if totalWait>waitTime:
            F.consoleLog(f'Waited more than 60sec {mFactory}_{mMachineId}', mId=mMachineId, db=mDatabase,tim=mProcTime,err=True,fm='main',level='Warning')
            S.disConnectSocket(mSocket)
            mEngineLoad.dispose()
            mEngineSource.dispose()
            mLoadMain.dispose()
            mLocalDb.dispose()
            mLocalMachineDb.dispose()
            return 0
        else:
            F.consoleLog(f'created folder {mFactory}_{mMachineId}', mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main' ,level='Info')
            os.mkdir(f'runningFactory/{mFactory}_{mMachineId}')



        mstartTime = time.time() #To track execution time of one machine
        F.consoleLog('mstartTime ',mstartTime, mFactory, mDatabase, mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main',level='Info')

        if mMachineType =='2':
            # process mt connect machine
            MT.processMtconnectMac( mFactory, mDatabase, mMachineId,mMachineTable,mEngineSource, mEngineLoad,mLocalMachineDb,
                                    mMachineIdToName, mMachineDeleted, mProcTime,mCustomMachineState,
                                    mMachineType, mSocket,mAnalyticsConfig)


        elif mMachineType =='4':
            # process io machine
            IO.processIoMac( mFactory, mDatabase, mMachineId,mMachineTable,
                           mGraphDataTable,mEngineSource, mEngineLoad,mLocalMachineDb,
                           mMachineIdToName, mMachineDeleted, mProcTime,mCustomMachineState,
                           mMachineType, mSocket,mAnalyticsConfig)

        else:
            # process setapp/no stacklight machine
            SA.processMachineid(mFactory, mDatabase, mMachineId,mMachineTable,mLookupTable,
                               mEngineSource,mEngineLoad,mLocalMachineDb,
                               mMachineIdToName,mMachineDeleted, mProcTime,mCustomMachineState,
                               mMachineType, mSocket,mAnalyticsConfig, mPartsFinish)





        if C.source_credentials[mFactory]['dbIp'] == C.THISSCRIPTFORIP:
            partAnalyticsStartTime = time.time() #To track execution time
            try:
            # if True:
                # partFunctions.processMachine( mMachineId,mEngineSource, mProcTime,mLocalDb,mLocalMachineDb, mMachineTable, mLoadMain,mDatabase,mSocket, mAnalyticsConfig)
                partFunctionsOld.processMachine( mMachineId,mEngineSource, mProcTime,mLocalDb,mLocalMachineDb, mMachineTable,mDatabase,mSocket, mAnalyticsConfig)
            except Exception as e1:
                F.consoleLog('error while part analytics ',e1 , mId=mMachineId, db=mDatabase,tim=mProcTime,err=True,fm='main',level='Error')
            # command = subprocess.Popen(['python', 'runAnalyticsForOneFactory.py', '-d', mDatabase], cwd=r'partAnalyitcs_test/')
            partAnalyticsEndtTime = time.time() #To track execution time
            F.consoleLog(f"partanalyticsTime machine wise  --- {(partAnalyticsEndtTime - partAnalyticsStartTime)} seconds --- to finish one machine {mFactory} {mMachineId}",
                          mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main',level='Info'  )





            storefactRuntime = time.time() #To track execution time
            try:
                process1 = Process(target=storefacttableProcess, args=( mFactory, mMachineId,mProcTime, mDatabase))
                process1.start()
                # storefacttableProcess(mFactory, [mMachineId],mProcTime,mSocket,mEngineLoad, mLocalDb, mLoadMain, mDatabase)
            except Exception as e2:
                F.consoleLog('error while storefacttableProcess ',e2 ,mMachineId,mFactory, mId=mMachineId, db=mDatabase,tim=mProcTime,err=True,fm='main',level='Error' )
            storefactEndtTime = time.time() #To track execution time
            # command = subprocess.Popen(['python', 'storeFact.py', '-f', mFactory, '-m', str(mMachineId)])
            F.consoleLog(f"store fact machine wise  --- {(storefactEndtTime - storefactRuntime)} seconds --- to finish one machine {mFactory} {mMachineId}" , mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main',level='Info')




            # we are waiting to complete command because its creating issue of mDatabase locked
            subprocess.Popen([PYTHON_ENV, 'createStateTables.py', '-f', mFactory, '-m', str(mMachineId)])
            # out, err = command.communicate() #make the script wait for the command complete

        if C.SHALLOWDEBUG  or C.DEBUG:
            F.consoleLog(f"Took  --- {(time.time() - mstartTime)} seconds --- to finish one machine {mFactory} {mMachineId}", mId=mMachineId, db=mDatabase,tim=mProcTime,fm='main',level='Debug' )
        os.rmdir(f'runningFactory/{mFactory}_{mMachineId}')

    except Exception as e3:
        F.consoleLog(f'Skiped machineId {mMachineId} due to Error ',e3, mId=mMachineId, db=mDatabase,tim=mProcTime,err=True,fm='main',level='Error')
        # F.sendEmail(mMachineId,mDatabase,mProcTime,C.EMAILRECIVER, emailSubject='error in analytics process', emailBody=f'There is error in machineid {mMachineId} and factory {mFactory} error is {e3}')
        traceback.print_exc()
    finally:
        S.disConnectSocket(mSocket)
        mEngineLoad.dispose()
        mEngineSource.dispose()
        mLoadMain.dispose()
        mLocalDb.dispose()


# procTime=datetime.datetime.utcnow() # get currunt time/time whane analytics got run
# procTime=datetime.datetime.utcnow()+datetime.timedelta(seconds = C.addsecond)




if __name__ == "__main__":



    # Get factory/machine name from command line
    # construct the argument parse
    ap = argparse.ArgumentParser()
    ap.add_argument("-f", "--factory_name", required=True,
                    help='Name of factories coma separated ex. \
                    "Precima Production AB, Momento AB"')
    ap.add_argument("-m", "--machine_id", help='machine id ',default='all', required=False )
    args = vars(ap.parse_args())

    # factoryNames = [ 'test_nytt'] # use fixed factory name while debuging
    factoryNames = args['factory_name'].split(',')
    factoryNames = [i.strip() for i in factoryNames] #remove unnecessary space

    machineIsSpecified = args['machine_id'].split(',')
    machineIsSpecified = [i.strip() for i in machineIsSpecified] #remove unnecessary space
    F.consoleLog('slected machines are ', machineIsSpecified,fm='main',level='Info')



    # create connection with socket
    socket = S.connectSocket()




    try:
        #process each factory
        for factory in factoryNames:
            factoryStartTime = time.time() #To track execution time of script
            F.consoleLogTitle(
            'Running process on '
            +str(factory)+' '
            +str(C.source_credentials[factory]['dbName'])
            )


            jobs = []

            # get database from factory name
            database = C.source_credentials[factory]['dbName']
            print('database', database)
            sourceIp = C.source_credentials[factory]['dbIp']
            print('sourceIp', sourceIp)
            if sourceIp != C.THISSCRIPTFORIP:
                continue
            procTime = T.getCurruntTime(database)


            #Read data from database and write to local db
            command1 = subprocess.Popen([PYTHON_ENV, 'readData.py', '-f', factory])
            out, err = command1.communicate() #make the script wait for the command complete
            # connection with database
            print('factory', factory)
            print('database', database)
            engineSource = D.connectSource(factory, database)
            print('engineSource', engineSource)
            engineLoad = D.connectLoad(factory)
            localDb = create_engine(f'sqlite:///Database/{sourceIp}_{database}_DB.db')
            # partLocalDb = create_engine(
            # f'sqlite:///partAnalyitcs_test/Database/{sourceIp}_{database}_DB.db')
            loadMain = D.connectMainInLoad(factory)


            # reading table from factory
            machineTable = D.readTableFromDb(localDb, tableName=C.MACHINETABLENAME)
            lookupTable = D.readTableFromDb(localDb,
                                            queryString='SELECT * FROM ' +
                                            str(C.COLOURLOOKUPTABLENAME))
            # statelog = D.readTableFromDb(localDb, tableName=C.mcStateTable)
            graphDataTable = D.readTableFromDb(localDb, tableName=C.load_data[factory]['loadTable'])
            customMachineState = D.readTableFromDb(localDb, tableName='customMachineState')

            partsFinish = D.readTableFromDb(engineSource, tableName='machinePartsFinish')
            # read analytics config table ( we are using reset Parameter only for now )
            analyticsConfig = D.readTableFromDb(loadMain, tableName= C.ANALYTICSCONFIGTABLE )
            analyticsConfig = dict(zip(analyticsConfig['Parameter'], analyticsConfig['Value']))

            # formate machine table to dictonary
            machineNameToId = dict(zip(machineTable[C.MCMACHINENAME],machineTable[C.MCMACHINEID]))
            machineIdToName = dict(zip(machineTable[C.MCMACHINEID],machineTable[C.MCMACHINENAME]))
            machineDeleted = dict(zip(machineTable[C.MCMACHINEID], machineTable[C.MCISDELETED]))

            # get machine ids to run analytics on
            machineIds = list(machineTable[machineTable[C.MCISDELETED]=='0'][C.MCMACHINEID].unique())
            if machineIsSpecified != ['all']:
                machineIds = [ int(i) for i in machineIsSpecified ]
            # machineIds = [480]

            # if C.runForSpecificMachine:
            #     machineIds = C.runFor

            F.consoleLog('Total ', len(machineIds), ' machines to process',db=database,tim=procTime,fm='main',level='Info' )


            for machineId in machineIds:

                # if machine is deleted stop execution
                if machineId not in machineTable[C.MCMACHINEID].unique():
                    F.consoleLog(machineId, 'is not valid ',
                                  mId=machineId, db=database,tim=procTime,fm='main',level='Info')
                    continue

                if int(machineDeleted[machineId]) :
                    F.consoleLog('machine Id ',
                                machineId, 'is deleted ',
                                mId=machineId,
                                db=database,tim=procTime,fm='main',level='Info')
                    continue

                machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
                F.consoleLog('starting process', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
                process = Process(name=f'{database}_{machineId}',
                                  target=runForOneMachine,
                                  args=( factory, database,
                                         machineId,machineTable,
                                         lookupTable,graphDataTable,
                                         machineIdToName, machineDeleted,
                                         procTime,customMachineState, machineType,
                                         analyticsConfig,partsFinish))
                jobs.append(process)
            F.consoleLog('jobs are ', jobs,fm='main',level='Info')
            try:
                if len(jobs)>0:
                    F.consoleLog('waiting for jobs are ', jobs,fm='main',level='Info')
                    for chunckJob in chunks(jobs,CONCURRENTPROCESS):
                        for process in chunckJob:
                            process.start()
                            # process.join()
                        # for j in chunckJob:
                        #     j.join(timeout = 3600)
                        #     if j.is_alive():
                        #         F.consoleLog('process took more than 3600 sec terminate process',
                        #                      j,db=database,tim=procTime,err=True,fm='main',level='Info')
                        #         j.terminate()

                    # for process in jobs:
                    #     process.join()


            except Exception as e:
                F.consoleLog('Error while waiting for multi process',
                              e, tim=procTime,err=True,fm='main',level='Error')
            # facId = int(re.findall(r'\d+', database)[0])
            S.emittMethod(socket,'Analytics Complete', {"factoryId": int(database[14:])} )
            F.consoleLog(f'''____    Process finished on  {database} in {time.time() - factoryStartTime}  seconds  ___ {procTime} part analytics time is ''',db=database,tim=procTime,fm='main',level='Info' )
            F.removelogs(database, procTime)

    except Exception as e:
        F.consoleLog('error while running process on factory ',
                      e,db=database,err=True,fm='main',level='Error')
    finally:
        # clean up before finish
        S.disConnectSocket(socket)
        engineSource.dispose()
        localDb.dispose()
        loadMain.dispose()
        # engineLoad.dispose()
        # partLocalDb.dispose()
    F.consoleLog(f'''____ process finished on all factories {time.time() - startTime}  seconds  ___ '''
                 ,db=database,fm='main',level='Info')
