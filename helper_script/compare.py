from sqlalchemy import create_engine
import pandas as pd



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
        return 'notExist'
    return None



destination = create_engine(f'mysql+mysqlconnector://root:Danish@44@localhost:3306/r_nytt_factory1')
print('connected destination')

analyticsData = readTableFromDb(destination, tableName= 'analyticsGraphData_Dc')
analyticsData2 = readTableFromDb(destination, tableName= 'analyticsGraphData')
print(analyticsData)

for machineId in analyticsData['machineId'].unique():
    print('machineId ', machineId)
    machinewise_hourtable = analyticsData[analyticsData['machineId'] == machineId]
    # machinewise_hourtable2 = analyticsData2[analyticsData2['machineId'] == machineId]



    # issuelist.append(f"\n\n** Machine id {machineId} Machine started from  {firstTimeInBetalog.iloc[0,0].date()} hour {firstTimeInBetalog.iloc[0,0].hour} \n")
    for GroupDate in machinewise_hourtable.groupby('date'):
        print('date ', GroupDate[0])

        all_hours = GroupDate[1].hour.unique()

        for GroupHour in GroupDate[1].groupby('hour'):
            compare = analyticsData2[(analyticsData2['machineId']==machineId) & (analyticsData2['date']==GroupDate[0]) & (analyticsData2['hour']==GroupHour[0]) ]
            print('comparing...')
            df_diff = pd.concat([GroupHour[1],compare]).drop_duplicates(keep=False)
            if not(df_diff.empty):
                df_diff.to_csv(f'{machineId}_{(str(GroupDate[0].date()))}_{str(GroupHour[0])}diffrenceTable.csv')

            # GroupHour[1].compare(compare)
            # if GroupHour[1] != compare:
            #     print(GroupHour[1])
            #     print(compare)
