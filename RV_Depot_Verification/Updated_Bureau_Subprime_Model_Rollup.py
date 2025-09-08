import json
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import json
import numpy as np

SC_category_dict = {
    'Check Credit Or Line Of Credit': 'Credit_Line',
    'Revolving Charge Account': 'Charge_Account',
    'Auto Loan': 'Auto',
    'Credit Card, Terms REV': 'Credit_Card',
    'Credit Line Secured, Revolving': 'Credit_Line',
    'Education Loan': 'Student_Loan',
    'Lease': 'Lease',
    'Debit Card': 'Debit_Card'
}

SC_unsecured_loan_type = ['Debit Card', 'Credit Card, Terms REV']
SC_secured_loan_type = ['Secured Loan', 'Government Secured Guaranteed Loan']

# acc type
# credit line, installment, mortgage, open, revolving
SC_type_code = {'credit line': 'Credit_Line', 'installment': 'Installment', 'open': 'Open_Account', 'revolving': 'Revolving', 'mortgage': 'Mortgage'}

# payment pattern 
# C=Current, 1-6=# Months Late, 7=Wage Earner Plan, 8=Repossession, 9=Collection, N=No Activity, X=No Data.
SC_payment_pattern_dict = {'C':'*', '2':'2', '3':'3', '4':'4', '5':'5', '6':'6', '7':'W', '8':'R', '9':'C'}

def SC_payment_pattern(pattern):
    cdm_pattern = []
    if pattern is not None:
        for val in pattern:
            cdm_pattern.append(SC_payment_pattern_dict.get(val, 'X'))
        return ''.join(cdm_pattern)
        

def SC_debt(loan_type):
    if loan_type:
        if loan_type in SC_unsecured_loan_type:
            return 'Unsecured'
        elif loan_type in SC_secured_loan_type:
            return 'Secured'
        else:
            return 'Unclassified'
    else:
        return 'Unclassified'
    
    
def get_bk_code(code, paid_date):
    if paid_date:
        return 'disch'
    elif code in ['7', '13']:
        return code
    else:
        return 'UKN'
    

def Replace_X(payment_pattern):
    New_payment_pattern = ''
    
    # Scenarios I, if Payment Pattern has only X and X, we are simple replacing by C

    if len(payment_pattern) == payment_pattern.count('X'):
        payment_pattern = payment_pattern.replace('X','*')
        New_payment_pattern = payment_pattern
    else:
        pass
    
    # Replacing last character of payment pattern by the first NON X and N character from the right side

    if len(payment_pattern)>0 and payment_pattern[-1] in ['X']:
        payment_pattern = list(reversed(payment_pattern))
        for b in range(len(payment_pattern)):
            if payment_pattern[b] not in ['X']:
                payment_pattern[0] = payment_pattern[b]
                break 
        payment_pattern = list(reversed(payment_pattern))   
        New_payment_pattern = ''.join(payment_pattern)  #  21CCNCNXX XXNCNCC12 CXNCNCC12 21CCNCNXC 
    else:
        pass
    
    # Replacing every N and X by it's next Character
    
    if len(payment_pattern)>0 and len(payment_pattern) != payment_pattern.count('X'):
        payment_pattern = list(payment_pattern)
        while any(k in payment_pattern for k in ['X']):
            for n in range(len(payment_pattern)):
                if payment_pattern[n] in ['X']:
                    payment_pattern[n] = payment_pattern[n+1]
        New_payment_pattern = ''.join(payment_pattern)
    else:
        pass
    
    return New_payment_pattern

def CDM_Transform_Raw_SC(data):

    try:
        CR = data['Results']['bureau_xml_data']['XPN_Report']['CREDIT_RESPONSE']
    except:
        CR = None

    #####                Tradelines

    All_Trades = []
    if CR != None and 'CREDIT_LIABILITY' in CR and CR['CREDIT_LIABILITY'] not in ['',None,[],{}]:
        if type(CR['CREDIT_LIABILITY'])==list:
            All_Trades = CR['CREDIT_LIABILITY'].copy()
        elif type(CR['CREDIT_LIABILITY'])==dict:
            All_Trades.append(CR['CREDIT_LIABILITY'])
        else:
            All_Trades = []
    else:
        All_Trades = []
    
    # CoApp_TL = 1 if All_Trades != [] and any(bor_id['BorrowerID'] =='BorRec0002' for bor_id in All_Trades)==True else 0


    #####               Inquiry

    All_Inquiry = []
    if CR != None and 'CREDIT_INQUIRY' in CR and CR['CREDIT_INQUIRY'] not in ['',None,[],{}]:
        if type(CR['CREDIT_INQUIRY'])==list:
            All_Inquiry = CR['CREDIT_INQUIRY'].copy()
        elif type(CR['CREDIT_INQUIRY'])==dict:
            All_Inquiry.append(CR['CREDIT_INQUIRY'])
        else:
            All_Inquiry = []
    else:
        All_Inquiry = []

    # CoApp_Inq = 1 if All_Inquiry != [] and any(bor_id['BorrowerID'] =='BorRec0002' for bor_id in All_Inquiry)==True else 0

    #####               Bankruptcy

    All_BK= []
    if CR != None and 'CREDIT_PUBLIC_RECORD' in CR and CR['CREDIT_PUBLIC_RECORD'] not in ['',None,[],{}]:
        if type(CR['CREDIT_PUBLIC_RECORD'])==list:
            All_BK = CR['CREDIT_PUBLIC_RECORD'].copy()
        elif type(CR['CREDIT_PUBLIC_RECORD'])==dict:
            All_BK.append(CR['CREDIT_PUBLIC_RECORD'])
        else:
            All_BK = []
    else:
        All_BK = []
    
    # CoApp_BK = 1 if All_BK != [] and any(bor_id['BorrowerID'] =='BorRec0002' for bor_id in All_BK)==True else 0


    #####               Collection

    All_Coll= []
    if All_Trades != [] :
        for co_ in All_Trades:
            if ( ('CreditLoanType' in co_ and co_['CreditLoanType'] == 'Collection Attorney') or ('_CURRENT_RATING' in co_ and '_Type' in co_['_CURRENT_RATING'] and  co_['_CURRENT_RATING']['_Type'] == 'Collection')):
                All_Coll.append(co_)
            else:
                continue
    else:
        All_Coll = []
    # CoApp_Coll = 1 if All_Coll != [] and any(bor_id['BorrowerID'] =='BorRec0002' for bor_id in All_Coll)==True else 0

    ########################                               ##############################                     ################
    
    date_format = "%Y-%m-%d"

    transformed_attributes = {}
    transformed_attributes['CDM'] = {}
    
    transformed_attributes['CDM']['Raw'] = {}
    transformed_attributes['CDM']['Raw']['created_date'] = datetime.strftime(datetime.now(),"%Y-%m-%dT%H:%M:%S")
    transformed_attributes['CDM']['Raw']['Applicants'] = []
    

    # if CoApp_TL ==0:
    transformed_attributes['CDM']['Raw']['Applicants'].append(0)
    transformed_attributes['CDM']['Raw']['Applicants'][0] = {}
    transformed_attributes['CDM']['Raw']['Applicants'][0]['TL'] = []
    transformed_attributes['CDM']['Raw']['Applicants'][0]['INQ'] = []
    transformed_attributes['CDM']['Raw']['Applicants'][0]['BK'] = []
    transformed_attributes['CDM']['Raw']['Applicants'][0]['COL'] = []
    # else:
    #     transformed_attributes['CDM']['Raw']['Applicants'].append(0)
    #     transformed_attributes['CDM']['Raw']['Applicants'].append(1)
    #     transformed_attributes['CDM']['Raw']['Applicants'][0],transformed_attributes['CDM']['Raw']['Applicants'][1] = {},{}
    #     transformed_attributes['CDM']['Raw']['Applicants'][0]['TL'],transformed_attributes['CDM']['Raw']['Applicants'][1]['TL'] = [],[]
    #     transformed_attributes['CDM']['Raw']['Applicants'][0]['INQ'],transformed_attributes['CDM']['Raw']['Applicants'][1]['INQ'] = [],[]
    #     transformed_attributes['CDM']['Raw']['Applicants'][0]['BK'],transformed_attributes['CDM']['Raw']['Applicants'][1]['BK'] = [],[]
    #     transformed_attributes['CDM']['Raw']['Applicants'][0]['COL'],transformed_attributes['CDM']['Raw']['Applicants'][1]['COL'] = [],[]
             
         
    if All_Trades:
        for trade in All_Trades:
            
            trade_dict = {}
            try:
                trade_dict['TL_Open_Date'] = datetime.strptime(trade['_AccountOpenedDate'], '%Y-%m').strftime('%Y-%m-%d')
            except:
                continue
            trade_dict['TL_Report_Date'] = datetime.strptime(trade['_PAYMENT_PATTERN']['_StartDate'], '%Y-%m').strftime('%Y-%m-%d')
            trade_dict['TL_Type'] = SC_type_code[trade['_AccountType'].lower()] if trade['_AccountType'].lower() in SC_type_code else 'Unclassified'
            trade_dict['TL_Category'] = SC_category_dict[trade['CreditLoanType'].strip()] if trade['CreditLoanType'].strip() in SC_category_dict else 'Unclassified'
            trade_dict['TL_Debt'] = SC_debt(trade['CreditLoanType'].strip())
            trade_dict['TL_is_Closed'] = 1 if trade['_AccountStatusType'] == 'CLOSED' else 0
            trade_dict['TL_Status_Code'] = None
            trade_dict['TL_Credit_Limit'] = trade['_CreditLimitAmount'] if trade['_CreditLimitAmount'] and trade['_CreditLimitAmount']>0 else 0
            trade_dict['TL_High_Credit'] = trade['_HighCreditAmount'] if trade['_HighCreditAmount'] and trade['_HighCreditAmount']>0 else 0
            trade_dict['TL_High_Credit'] = max(trade_dict['TL_High_Credit'], trade_dict['TL_Credit_Limit'])
            trade_dict['TL_Balance'] = trade['_UnpaidBalanceAmount']
            trade_dict['TL_Payment_History_24m'] = Replace_X(SC_payment_pattern(str(trade['_PAYMENT_PATTERN']['_Data'])))
            try:
                trade_dict['TL_LastActivityDate'] = trade['_LastActivityDate']
            except:
                trade_dict['TL_LastActivityDate'] = None
            try:
                trade_dict['TL_Tenure'] = int(trade['_TermsDescription'].split(' ')[0]) if 'Months' in trade['_TermsDescription'] else None
            except:
                trade_dict['TL_Tenure'] = None
            trade_dict['TL_is_Authorised'] = 0
            trade_dict['TL_is_Repo_CO_Foreclosure'] = 1 if '8' in str(trade['_PAYMENT_PATTERN']['_Data']) else 0
            trade_dict['TL_is_Collection'] = 1 if '9' in str(trade['_PAYMENT_PATTERN']['_Data']) else 0
            trade_dict['TL_Lender_Name'] = trade['BorrowerID']

            transformed_attributes['CDM']['Raw']['Applicants'][0]['TL'].append(trade_dict)
            # if trade['BorrowerID'] == "BorRec0001": 
            #     transformed_attributes['CDM']['Raw']['Applicants'][0]['TL'].append(trade_dict)
            # else:
            #     transformed_attributes['CDM']['Raw']['Applicants'][1]['TL'].append(trade_dict)

    if All_Inquiry:
        for inquiry in All_Inquiry:
            inq_dict = {}
            inq_dict['INQ_Date'] = inquiry['_Date']
            inq_dict['INQ_Category'] = 'Unclassified'
            inq_dict['INQ_Industry_Code'] = inquiry['_AccountTypeCode']

            transformed_attributes['CDM']['Raw']['Applicants'][0]['INQ'].append(inq_dict)

            # if inquiry['BorrowerID'] == "BorRec0001": 
            #     transformed_attributes['CDM']['Raw']['Applicants'][0]['INQ'].append(inq_dict)
            # else:
            #     transformed_attributes['CDM']['Raw']['Applicants'][1]['INQ'].append(inq_dict)

    if All_BK:
        for bk in All_BK:
            bk_dict = {}
            bk_dict['BK_Report_Date'] = datetime.strptime(bk['_FiledDate'], '%Y-%m').strftime('%Y-%m-%d')
            bk_dict['BK_Paid_Date'] = datetime.strptime(bk['_DispositionDate'], '%Y-%m').strftime('%Y-%m-%d') if '_DispositionDate' in bk and bk['_DispositionDate'] else None
            bk_dict['BK_Chapter_Code'] = get_bk_code(bk['_Type'].replace('BankruptcyChapter', ''), bk_dict['BK_Paid_Date'])
            bk_dict['BK_Individual_Joint_Flag'] = 'I' #default
            
            transformed_attributes['CDM']['Raw']['Applicants'][0]['BK'].append(bk_dict)

            # if bk['BorrowerID'] == "BorRec0001": 
            #     transformed_attributes['CDM']['Raw']['Applicants'][0]['BK'].append(bk_dict)
            # else:
            #     transformed_attributes['CDM']['Raw']['Applicants'][1]['BK'].append(bk_dict)
            
    if All_Coll:
        for collection in All_Coll:
            col_dict = {}
            col_dict['COL_Assign_Date'] = datetime.strptime(collection['_AccountReportedDate'], '%Y-%m').strftime('%Y-%m-%d')
            col_dict['COL_Status'] = 'D' if collection['_UnpaidBalanceAmount'] > 0 else 'P'
            col_dict['COL_Original_Amount'] = collection['_UnpaidBalanceAmount']
            col_dict['COL_Current_Balance'] = collection['_UnpaidBalanceAmount']
            col_dict['COL_Category'] = SC_category_dict[trade['CreditLoanType'].strip()] if trade['CreditLoanType'].strip() in SC_category_dict else 'Unclassified'
            
            transformed_attributes['CDM']['Raw']['Applicants'][0]['COL'].append(col_dict)

            # if collection['BorrowerID'] == "BorRec0001": 
            #     transformed_attributes['CDM']['Raw']['Applicants'][0]['COL'].append(col_dict)
            # else:
            #     transformed_attributes['CDM']['Raw']['Applicants'][1]['COL'].append(col_dict)
            
                    
    return transformed_attributes


####################    Creating Rollup Variables for Subprime Model  ####################################


cat_lst = ['Cat_Credit_Card',
           'Cat_Auto',
           'Cat_Mortgage',
           'Cat_Personal_Loan',
           'Cat_Debit_Card',
           'Cat_Credit_Line',
           'Cat_Lease',
           'Cat_Medical',
           'Cat_Single_Payment_Loan',
           'Cat_Utility',
           'Cat_Student_Loan',
           'Cat_Secured_Credit_Card',
           'Cat_Charge_Account',
           'Cat_Home_Equity',
           'Cat_Unsecured',
           'Cat_Secured',
           'Cat_Unclassified']

type_lst = ['Type_Installment', 'Type_Revolving', 'Type_Open_Account', 'Type_Credit_Line', 'Type_Unclassified']

debt_lst = ['Debt_Unsecured', 'Debt_Secured', 'Debt_Unclassified']

class tryExceptManager:
    def __enter__(self): pass
    def __exit__(self, *args): return True

# Tradeline
def rollup_TL_cat_type_attr(trade_lst, open_trade_lst, trade_bal_lst, trade_limit_lst, type_flg=0):
    trade_rollup_dict = {}
    trade_cat = cat_lst if type_flg==0 else (type_lst if type_flg==1 else debt_lst)
    for cat in trade_cat:
        category = cat.replace('Cat_', '').replace('Type_', '').replace('Debt_', '')
        trade_bal_lst = [bal if bal else 0 for bal in trade_bal_lst]
        trade_limit_lst = [limit if limit else 0 for limit in trade_limit_lst]
        try:
            trade_rollup_dict['TL_Ever_Flag_'+cat] = 1 if category in trade_lst else 0
            trade_rollup_dict['TL_Count_'+cat] = sum([1 for trade in trade_lst if trade==category])
            trade_rollup_dict['TL_Count_Open_'+cat] = sum([1 for trade in open_trade_lst if trade==category])
            trade_rollup_dict['TL_Total_Balance_'+cat] = sum([bal for trade, bal in zip(open_trade_lst, trade_bal_lst) if trade==category])
            trade_rollup_dict['TL_Total_Limit_'+cat] = sum([limit for trade, limit in zip(open_trade_lst, trade_limit_lst) if trade==category])
            trade_rollup_dict['TL_Utilization_'+cat] = trade_rollup_dict['TL_Total_Balance_'+cat]/trade_rollup_dict['TL_Total_Limit_'+cat] if trade_rollup_dict['TL_Total_Limit_'+cat]>0 else (None if trade_rollup_dict['TL_Count_Open_'+cat]==0 else 0) 
        except:
            print(trade_limit_lst)
            raise Exception
    trade_rollup_dict['TL_Count_All_Trades'] = len(trade_lst)
    trade_rollup_dict['TL_Count_Open_All_Trades'] = len(open_trade_lst)
    trade_rollup_dict['TL_Total_Balance_All_Trades'] = sum(trade_bal_lst)
    trade_rollup_dict['TL_Total_Limit_All_Trades'] = sum(trade_limit_lst)
    trade_rollup_dict['TL_Utilization_All_Trades'] = sum(trade_bal_lst)/sum(trade_limit_lst) if trade_limit_lst and sum(trade_limit_lst)>0 else (None if len(open_trade_lst)==0 else 0)
    trade_rollup_dict['TL_Open_Ratio_All_Trades'] = round(len(open_trade_lst)/len(trade_lst), 3) if trade_lst else (None if len(open_trade_lst)==0 else 0)
    
    return trade_rollup_dict

def rollup_TL_type_attr(trade_type_lst, date_diff_lst):
    tl_rollup_dict = {}
    
    tl_rollup_dict['TL_Count_6M_All_Trades'] = sum([1 for days in date_diff_lst if days<=6*30])
    tl_rollup_dict['TL_Count_12M_All_Trades'] = sum([1 for days in date_diff_lst if days<=12*30])
    tl_rollup_dict['TL_Count_24M_All_Trades'] = sum([1 for days in date_diff_lst if days<=24*30])

    for trade_type in type_lst:
        trade_type_ = trade_type[5:]
        selected_trade_type_lst = [ddiff for ttype, ddiff in zip(trade_type_lst, date_diff_lst) if ttype==trade_type_]
        if len(selected_trade_type_lst)>0:
            tl_rollup_dict['TL_Months_since_First_'+trade_type] = sorted(selected_trade_type_lst)[-1]//30
            tl_rollup_dict['TL_Months_since_Recent_'+trade_type] = sorted(selected_trade_type_lst)[0]//30
        else:
            tl_rollup_dict['TL_Months_since_First_'+trade_type] = None
            tl_rollup_dict['TL_Months_since_Recent_'+trade_type] = None

    tl_rollup_dict['TL_Months_since_First_All_Trades'] = sorted(date_diff_lst)[-1]//30 if date_diff_lst else None
    tl_rollup_dict['TL_Months_since_Recent_All_Trades'] = sorted(date_diff_lst)[0]//30 if date_diff_lst else None
    
    sorted_trade_type_lst = sorted(list(zip(trade_type_lst, date_diff_lst)), key=lambda x: x[1])

    sorted_trade_type_lst = sorted_trade_type_lst if len(sorted_trade_type_lst)!=0 else None

    tl_rollup_dict['TL_Type_First'] = sorted_trade_type_lst[-1][0] if sorted_trade_type_lst is not None else None
    tl_rollup_dict['TL_Type_Recent'] = sorted_trade_type_lst[0][0] if sorted_trade_type_lst is not None else None
    tl_rollup_dict['TL_Type_is_First_Installment'] = 1 if tl_rollup_dict['TL_Type_First']=='Installment' else 0
    tl_rollup_dict['TL_Type_is_First_Revolving'] = 1 if tl_rollup_dict['TL_Type_First']=='Revolving' else 0
    tl_rollup_dict['TL_Type_is_First_Open'] = 1 if tl_rollup_dict['TL_Type_First']=='Open_Account' else 0
    tl_rollup_dict['TL_Type_is_First_Unclassified'] = 1 if tl_rollup_dict['TL_Type_First']=='Unclassified' else 0
    tl_rollup_dict['TL_Type_is_Recent_Installment'] = 1 if tl_rollup_dict['TL_Type_Recent']=='Installment' else 0
    tl_rollup_dict['TL_Type_is_Recent_Revolving'] = 1 if tl_rollup_dict['TL_Type_Recent']=='Revolving' else 0
    tl_rollup_dict['TL_Type_is_Recent_Open'] = 1 if tl_rollup_dict['TL_Type_Recent']=='Open_Account' else 0
    tl_rollup_dict['TL_Type_is_Recent_Unclassified'] = 1 if tl_rollup_dict['TL_Type_Recent']=='Unclassified' else 0
    return tl_rollup_dict

def TL_helper_tenure(tenure):
    if tenure is None:
        return 0
    else:
        tenure = str(tenure)
        if tenure[-1]=='M':
            return int(tenure[:-1])
        elif tenure[-1]=='Y':
            return int(tenure[:-1]*12)
        else:
            return int(tenure)
        
def rollup_TL_mort_emi_attr(trade_zip):
    tl_rollup_dict = {}
    mortgage_loan_EMI_lst = [round(abs((limit - bal))/TL_helper_tenure(tenure),3) for cat, bal, limit, tenure in trade_zip if cat=='Mortgage' and TL_helper_tenure(tenure)>0]
    if len(mortgage_loan_EMI_lst)>0:    
        mortgage_bal = [bal for cat, bal, limit, tenure in trade_zip if cat=='Mortgage' and TL_helper_tenure(tenure)>0]
        mortgage_loan_pay_tenure_lst = [round(bal/emi, 3) if emi!=0 else 0 for emi, bal in zip(mortgage_loan_EMI_lst, mortgage_bal)]
        tl_rollup_dict['mortgage_loan_EMI'] = sum(mortgage_loan_EMI_lst)
        tl_rollup_dict['mortgage_loan_pay_tenure'] = max(mortgage_loan_pay_tenure_lst)
    else:
        tl_rollup_dict['mortgage_loan_EMI'] = None
        tl_rollup_dict['mortgage_loan_pay_tenure'] = None
    return tl_rollup_dict



# Tradeline payment history
def rollup_TL_check_delinquency(payment_history_lst, lst_flg=None):
    result = []
    for payment_hist in payment_history_lst:
        result.append(any(i > 1 for i in payment_hist))
    if lst_flg is None:
        return int(any(result))
    return result

def rollup_TL_delinquency_time(payment_history_lst, time='first'):
    result = []
    for payment_hist in payment_history_lst:
        if time=='first':
            for i in range(len(payment_hist)-1,-1, -1):
                if payment_hist[i]>1:
                    result.append(i+1)
                    break
        else:
            for i in range(len(payment_hist)):
                if payment_hist[i]>1:
                    result.append(i)
                    break
    if result:
        if time=='first':
            return max(result)
        else:
            return min(result)
    return 0     

def rollup_TL_delinquent_count(payment_history_lst, dpd=None, interval=None):
    if dpd is None and interval is None:
        return sum([sum([1 for delinq in payment_history if delinq>1]) for payment_history in payment_history_lst])
    elif interval is None:
        return sum([sum([1 for delinq in payment_history if delinq==dpd]) for payment_history in payment_history_lst])
    elif dpd is None:
        return sum([sum([1 for delinq in payment_history[interval[0]:interval[1]] if delinq>1]) for payment_history in payment_history_lst])
    else:
        return sum([sum([1 for delinq in payment_history[interval[0]:interval[1]] if delinq==dpd]) for payment_history in payment_history_lst])

def rollup_TL_highest_delinquency(payment_history_lst, interval=None):
    if interval is None:
        return max([max(payment_history) for payment_history in payment_history_lst])
    else:
        return max([max(payment_history[interval[0]:interval[1]]) for payment_history in payment_history_lst])
    
def rollup_TL_auto_mortgage_vs_other_delinquency(payment_history_lst, trade_cat_lst, trade_bal_lst, trade_derogatory_lst, reported_dt_diff_lst):
    tl_curr_del_max_bal_auto_mortgage, tl_curr_del_max_bal_non_auto_mortgage = 0, 0
    tl_12m_del_max_bal_auto_mortgage, tl_12m_del_max_bal_non_auto_mortgage = 0, 0
    tl_13m_36m_derrogatory = 0
    with tryExceptManager():tl_curr_del_max_bal_auto_mortgage = max([tb for ph, tc, tb in zip(payment_history_lst, trade_cat_lst, trade_bal_lst) if ph[0]>0 and tc in ['Auto','Mortgage']])
    with tryExceptManager():tl_curr_del_max_bal_non_auto_mortgage = max([tb for ph, tc, tb in zip(payment_history_lst, trade_cat_lst, trade_bal_lst) if ph[0]>0 and not tc in ['Auto','Mortgage']])
    with tryExceptManager():tl_12m_del_max_bal_auto_mortgage = max([tb for ph, tc, tb in zip(payment_history_lst, trade_cat_lst, trade_bal_lst) if max(ph[0:12])>2 and tc in ['Auto','Mortgage']])
    with tryExceptManager():tl_12m_del_max_bal_non_auto_mortgage = max([tb for ph, tc, tb in zip(payment_history_lst, trade_cat_lst, trade_bal_lst) if max(ph[0:12])>2 and not tc in ['Auto','Mortgage']])
    
    with tryExceptManager():tl_13m_36m_derrogatory = sum([tb for dr, rdt, tb in zip(trade_derogatory_lst, reported_dt_diff_lst, trade_bal_lst) if dr==1 and (13<=rdt<=36)])
                                                                
    return {'TL_Delinquency_Max_Balance_Auto_Mortgage_Curr':tl_curr_del_max_bal_auto_mortgage, 
            'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_Curr':tl_curr_del_max_bal_non_auto_mortgage, 
            'TL_Delinquency_Max_Balance_Auto_Mortgage_12m':tl_12m_del_max_bal_auto_mortgage, 
            'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_12m':tl_12m_del_max_bal_non_auto_mortgage,
            'TL_Delinquency_Total_Derogatory_Balance_13m_36m': tl_13m_36m_derrogatory}

def rollup_TL_payment_history(payment_history_lst, trade_cat_lst, trade_bal_lst, trade_derogatory_lst, reported_dt_diff_lst):
    tl_rollup_dict = {}
    
    tl_rollup_dict['TL_Delinquency_is_Delinquent_24m'] = rollup_TL_check_delinquency(payment_history_lst) if payment_history_lst else None

    tl_rollup_dict['TL_Delinquency_Months_since_First'] = rollup_TL_delinquency_time(payment_history_lst, 'first') if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Months_since_Recent'] = rollup_TL_delinquency_time(payment_history_lst, 'recent') if payment_history_lst else None

    tl_rollup_dict['TL_Delinquency_30dpd_Count_24m'] = rollup_TL_delinquent_count(payment_history_lst, 2) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_60dpd_Count_24m'] = rollup_TL_delinquent_count(payment_history_lst, 3) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_90dpd_Count_24m'] = rollup_TL_delinquent_count(payment_history_lst, 4) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_120dpd_Count_24m'] = rollup_TL_delinquent_count(payment_history_lst, 5) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Count_6m'] = rollup_TL_delinquent_count(payment_history_lst, None, (0,6)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Count_12m'] = rollup_TL_delinquent_count(payment_history_lst, None, (0,12)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Count_24m'] = rollup_TL_delinquent_count(payment_history_lst, None, (0,24)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Count_6_12m'] = rollup_TL_delinquent_count(payment_history_lst, None, (6,12)) if payment_history_lst else None

    tl_rollup_dict['TL_Delinquency_Max_level_6m'] = rollup_TL_highest_delinquency(payment_history_lst, (0,6)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Max_level_12m'] = rollup_TL_highest_delinquency(payment_history_lst, (0,12)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Max_level_24m'] = rollup_TL_highest_delinquency(payment_history_lst, (0,24)) if payment_history_lst else None
    tl_rollup_dict['TL_Delinquency_Max_level_6m_12m'] = rollup_TL_highest_delinquency(payment_history_lst, (6,12)) if payment_history_lst else None

    try:
        tl_rollup_dict['TL_Delinquency_Max_level_Recent'] = max([payment_hist[rollup_TL_delinquency_time([payment_hist], 'recent')] for payment_hist in payment_history_lst]) if payment_history_lst else None
    except:
        print(payment_history_lst)
        for payment_hist in payment_history_lst:
            print(payment_hist)
            print(rollup_TL_delinquency_time([payment_hist], 'recent'))
        
    payment_hist_flg = [1 for payment_history in payment_history_lst if payment_history is not None]
    tl_rollup_dict['TL_Delinquency_Ratio_24m'] = sum(rollup_TL_check_delinquency(payment_history_lst, lst_flg=1))/(sum(payment_hist_flg) if payment_hist_flg else 1) if payment_history_lst else None
    
    return {**tl_rollup_dict, **rollup_TL_auto_mortgage_vs_other_delinquency(payment_history_lst, trade_cat_lst, trade_bal_lst, trade_derogatory_lst, reported_dt_diff_lst)}

def rollup_TL_repo_co_foreclosure(created_date, trade_reported_date_lst, trade_repo_co_foreclosure_lst):
    date_format = "%Y-%m-%d"
    tl_rollup_dict = {}
    
    month_diff_lst = [(created_date-datetime.strptime(reported_date,date_format)).days//30 if reported_date else None for reported_date in trade_reported_date_lst]
    tl_rollup_dict['repo_co_foreclosure_12mts_flag'] = int(any([1 for mdiff, repo_co_foreclosure in zip(month_diff_lst, trade_repo_co_foreclosure_lst) if mdiff and mdiff<=12 and repo_co_foreclosure==1]))
    tl_rollup_dict['repo_co_foreclosure_24mts_flag'] = int(any([1 for mdiff, repo_co_foreclosure in zip(month_diff_lst, trade_repo_co_foreclosure_lst) if mdiff and mdiff<=24 and repo_co_foreclosure==1]))
    tl_rollup_dict['repo_co_foreclosure_60mts_flag'] = int(any([1 for mdiff, repo_co_foreclosure in zip(month_diff_lst, trade_repo_co_foreclosure_lst) if mdiff and mdiff<=60 and repo_co_foreclosure==1]))
    
    return tl_rollup_dict


# Bankruptcy
def rollup_BK(bk_mdiff_lst, bk_IJ_flg_lst, bankruptcy_chapter_code_lst, bankruptcy_paid_lst):
    bk_rollup_dict = {}
    bk_lst = list(zip(bk_mdiff_lst, bk_IJ_flg_lst))
    
    bk_rollup_dict['BK_Count_Total_6m'] = sum([1 for mdiff, _ in bk_lst if mdiff<=6]) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Total_12m'] = sum([1 for mdiff, _ in bk_lst if mdiff<=12]) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Total_24m'] = sum([1 for mdiff, _ in bk_lst if mdiff<=24]) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Total_60m'] = sum([1 for mdiff, _ in bk_lst if mdiff<=60]) if bk_mdiff_lst else None
    
    bk_rollup_dict['BK_Count_Individual_6m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=6 and flg=='I']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Individual_12m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=12 and flg=='I']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Individual_24m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=24 and flg=='I']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Individual_60m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=60 and flg=='I']) if bk_mdiff_lst else None
    
    bk_rollup_dict['BK_Count_Joint_6m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=6 and flg=='J']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Joint_12m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=12 and flg=='J']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Joint_24m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=24 and flg=='J']) if bk_mdiff_lst else None
    bk_rollup_dict['BK_Count_Joint_60m'] = sum([1 for mdiff, flg in bk_lst if mdiff<=60 and flg=='J']) if bk_mdiff_lst else None
    
    bk_rollup_dict['BK_is_Chapter_7_13'] = sum([1 for code in bankruptcy_chapter_code_lst if code in ['7', '13']]) if bk_mdiff_lst else None
    
    if any(bankruptcy_paid_lst):
        bk_rollup_dict['BK_3y'] = max([1 if paid_yr_diff and (paid_yr_diff > 0 and paid_yr_diff <= 3) and code in ['dsp', 'disch'] else 0 for paid_yr_diff, code in zip(bankruptcy_paid_lst, bankruptcy_chapter_code_lst)]) if bk_mdiff_lst else None
        bk_rollup_dict['BK_disch_wo_date'] = sum([1 if (paid_yr_diff is None) and code in ['dsp', 'disch'] else 0 for paid_yr_diff, code in zip(bankruptcy_paid_lst, bankruptcy_chapter_code_lst)]) if bk_mdiff_lst else None
    else:
        bk_rollup_dict['BK_3y'] = None
        bk_rollup_dict['BK_disch_wo_date'] = None
        
    bk_rollup_dict['BK_ever'] = 1 if len(bk_mdiff_lst)>0 else 0
    return bk_rollup_dict


# Collection
def rollup_COL(col_amt_lst, col_status_lst, col_is_medical_lst):
    col_rollup_dict = {}
    col_amt_lst = [col if col else 0 for col in col_amt_lst]
    col_rollup_dict['COL_Count_Ever'] = len(col_amt_lst) if col_amt_lst else None
    col_rollup_dict['COL_Count_Not_Paid_Ever'] = sum([1 for status in col_status_lst if status=='D']) if col_amt_lst else None
    col_rollup_dict['COL_Count_Paid_Ever'] = sum([1 for status in col_status_lst if status=='P']) if col_amt_lst else None
    
    col_rollup_dict['COL_Amount'] = sum(col_amt_lst) if col_amt_lst else None
    col_rollup_dict['COL_Amount_Unpaid'] = sum([amt for status, amt in zip(col_status_lst, col_amt_lst) if status=='D']) if col_amt_lst else None
    col_rollup_dict['COL_Amount_Medical'] = sum([amt for medical, amt in zip(col_is_medical_lst, col_amt_lst) if medical==1]) if col_amt_lst else None
    col_rollup_dict['COL_Amount_NonMedical'] = sum([amt for medical, amt in zip(col_is_medical_lst, col_amt_lst) if medical==0]) if col_amt_lst else None

    col_rollup_dict['COL_is_Medical'] = (1 if col_rollup_dict['COL_Amount_Medical']>5000 else 0) if col_amt_lst else None
    col_rollup_dict['COL_is_NonMedical'] = (1 if col_rollup_dict['COL_Amount_NonMedical']>500 else 0) if col_amt_lst else None
    return col_rollup_dict


# Inquiry dedupe logic
# Any CU in last 15 days as auto
# Auto, Mortgage, Student Loan within 45 days
# Same Lender within 90 days
def equifax_inq_dedupe_helper(inq_lst, theshold, flg=0):
    final_ddiff_lst = []
    if inq_lst:
        inq_ddiff_lst = sorted([inq_tuple[0] for inq_tuple in inq_lst])
        inq_ddiff_lst_shft = [-theshold] + inq_ddiff_lst[:-1]
        diff_lst = [x1 - x2 for (x1, x2) in zip(inq_ddiff_lst, inq_ddiff_lst_shft)]
        if flg == 1:
            final_ddiff_lst = [{'INQ_Days_Diff': inq_tuple[0], 'INQ_Category': inq_tuple[1], 'INQ_Industry_Code': inq_tuple[2]} for inq_tuple, diff in zip(inq_lst, diff_lst) if diff>theshold]
        else:
            final_ddiff_lst = [inq_tuple for inq_tuple, diff in zip(inq_lst, diff_lst) if diff>theshold]
    return final_ddiff_lst

def dedupe_inquiries(inq_lst, created_dt):
#     date_format = "%Y-%m-%d"
#     created_date = datetime.strptime(created_dt.split(' ')[0], date_format)
    
    dedupe_inq_lst = [((created_dt-datetime.strptime(inq_dict['INQ_Date'], "%Y-%m-%d")).days, inq_dict['INQ_Category'], inq_dict['INQ_Industry_Code']) for inq_dict in inq_lst]

    auto_inq_lst = [inq_tuple for inq_tuple in dedupe_inq_lst if inq_tuple[1]=='Auto' or (inq_tuple[1]=='Credit_Union' and inq_tuple[0]<=15)]
    cu_inq_lst = [inq_tuple for inq_tuple in dedupe_inq_lst if inq_tuple[1]=='Credit_Union' and inq_tuple[0]>15]
    st_inq_lst = [inq_tuple for inq_tuple in dedupe_inq_lst if inq_tuple[1]=='Student_Loan']
    mort_inq_lst = [inq_tuple for inq_tuple in dedupe_inq_lst if inq_tuple[1]=='Mortgage']
    unclassified_inq_lst = [inq_tuple for inq_tuple in dedupe_inq_lst if inq_tuple[1]=='Unclassified']
 
    total_inq_lst = equifax_inq_dedupe_helper(auto_inq_lst, 45)+equifax_inq_dedupe_helper(cu_inq_lst, 45)+\
                    equifax_inq_dedupe_helper(st_inq_lst, 45)+equifax_inq_dedupe_helper(mort_inq_lst, 45)+unclassified_inq_lst
    
    industry_code_set = {inq_dict[2] for inq_dict in total_inq_lst}
    
    final_inq_lst = []
    for ind_cde in industry_code_set:
        final_inq_lst += (equifax_inq_dedupe_helper([inq_dict for inq_dict in total_inq_lst if inq_dict[2]==ind_cde], 90, 1))
        


    return final_inq_lst


# Inquiry
def rollup_INQ(inq_ddiff_lst, duped=False):
    inq_rollup_dict = {}
    suffix = '_with_Dedupe' if duped else '_no_Dedupe'
    inq_rollup_dict['INQ_Count_1m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30])
    inq_rollup_dict['INQ_Count_2m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30*2])
    inq_rollup_dict['INQ_Count_3m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30*3])
    inq_rollup_dict['INQ_Count_6m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30*6])
    inq_rollup_dict['INQ_Count_12m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30*12])
    inq_rollup_dict['INQ_Count_24m'+suffix] = sum([1 for ddiff in inq_ddiff_lst if ddiff<=30*24])
    
    inq_rollup_dict['INQ_Percentage_1m_to_3m'+suffix] = round(inq_rollup_dict['INQ_Count_1m'+suffix]/inq_rollup_dict['INQ_Count_3m'+suffix], 3) if inq_rollup_dict['INQ_Count_3m'+suffix]>0 else 0
    inq_rollup_dict['INQ_Percentage_3m_to_6m'+suffix] = round(inq_rollup_dict['INQ_Count_3m'+suffix]/inq_rollup_dict['INQ_Count_6m'+suffix], 3) if inq_rollup_dict['INQ_Count_6m'+suffix]>0 else 0
    inq_rollup_dict['INQ_Percentage_3m_to_12m'+suffix] = round(inq_rollup_dict['INQ_Count_3m'+suffix]/inq_rollup_dict['INQ_Count_12m'+suffix], 3) if inq_rollup_dict['INQ_Count_12m'+suffix]>0 else 0
    inq_rollup_dict['INQ_Percentage_6m_to_12m'+suffix] = round(inq_rollup_dict['INQ_Count_6m'+suffix]/inq_rollup_dict['INQ_Count_12m'+suffix], 3) if inq_rollup_dict['INQ_Count_12m'+suffix]>0 else 0
    inq_rollup_dict['INQ_Percentage_6m_to_Ever'+suffix] = round(inq_rollup_dict['INQ_Count_6m'+suffix]/inq_rollup_dict['INQ_Count_24m'+suffix], 3) if inq_rollup_dict['INQ_Count_24m'+suffix]>0 else 0

    inq_rollup_dict['INQ_since_Recent_Days'+suffix] = min(inq_ddiff_lst) if inq_ddiff_lst else None
    inq_rollup_dict['INQ_since_Recent_Months'+suffix] = min(inq_ddiff_lst)//30 if inq_ddiff_lst else None
    return inq_rollup_dict


def CDM_Roll_Up(app_json):
    # tradeline rollup
    final_tl_rollup_dict = {}
    date_diff_lst = []
    payment_hist_replacements_dict = {'*':'1', 'B':'6', 'R':'6', 'C':'6', 'W':'1', 'X': '1'}
    date_format = "%Y-%m-%d"
    created_date = datetime.now() 

    app_json['CDM']['Rolled_Up'] = {}
    app_json['CDM']['Rolled_Up']['Applicants'] = []

    if len(app_json['CDM']['Raw']['Applicants'])==1:
        app_json['CDM']['Rolled_Up']['Applicants'].append(0)
        app_json['CDM']['Rolled_Up']['Applicants'][0] = {}
    # else:
    #     app_json['CDM']['Rolled_Up']['Applicants'].append(0)
    #     app_json['CDM']['Rolled_Up']['Applicants'].append(1)
    #     app_json['CDM']['Rolled_Up']['Applicants'][0] = {}
    #     app_json['CDM']['Rolled_Up']['Applicants'][1] = {}

    for i in range(len(app_json['CDM']['Raw']['Applicants'])):

        trade_lst = [(trade['TL_Category'], trade['TL_Type'], trade['TL_Balance'], trade['TL_High_Credit'], 
                      trade['TL_Tenure'], trade['TL_Payment_History_24m'], trade['TL_Open_Date'], 
                      trade['TL_Report_Date'], trade['TL_is_Repo_CO_Foreclosure'], trade['TL_Debt'], 
                      trade['TL_is_Collection'], trade['TL_is_Authorised'], trade['TL_is_Closed']) 
                      for trade in app_json['CDM']['Raw']['Applicants'][i]['TL'] if trade['TL_Open_Date']]                            

        trade_cat_lst = [val[0] for val in trade_lst]
        trade_open_cat_lst = [val[0] for val in trade_lst if val[-1]==0]
        trade_bal_lst = [val[2] for val in trade_lst]
        trade_open_bal_lst = [val[2] for val in trade_lst if val[-1]==0]
        trade_open_limit_lst = [val[3] for val in trade_lst if val[-1]==0]
        trade_open_tenure_lst = [val[4] for val in trade_lst if val[-1]==0]
        trade_payment_hist_lst = [val[5] for val in trade_lst]
        trade_open_date_lst = [val[6] for val in trade_lst]
        trade_reported_date_lst = [val[7] for val in trade_lst]
        trade_repo_co_foreclosure_lst = [val[8] for val in trade_lst]
    
        trade_collection_lst = [val[10] for val in trade_lst]
        trade_derogatory_lst = [max(val1, val2) for val1, val2 in zip(trade_repo_co_foreclosure_lst, trade_collection_lst)]
        
        trade_type_lst = [val[1] for val in trade_lst]
        trade_open_type_lst = [val[1] for val in trade_lst if val[-1]==0]

        trade_debt_lst = [val[9] for val in trade_lst]
        trade_open_debt_lst = [val[9] for val in trade_lst if val[-1]==0]

        trade_zip = list(zip(trade_open_cat_lst, trade_open_bal_lst, trade_open_limit_lst, trade_open_tenure_lst))

        for open_date in trade_open_date_lst:
            open_date = datetime.strptime(open_date, date_format)
            date_diff_lst.append((created_date-open_date).days)

        reported_dt_diff_lst = [((created_date-datetime.strptime(reported_date,date_format)).days//30) if reported_date is not None else 9999 for reported_date in trade_reported_date_lst]


        trade_payment_hist_updt_lst = ["".join([payment_hist_replacements_dict.get(c, c) for c in payment_hist]) if payment_hist else None for payment_hist in trade_payment_hist_lst]
        
        payment_history_month_diff_lst = [((created_date-datetime.strptime(reported_date,date_format)).days//30, payment_hist) 
                                          for reported_date, payment_hist in zip(trade_reported_date_lst, trade_payment_hist_updt_lst) 
                                          if (payment_hist is not None) and (reported_date is not None)]
        
        ##  In Below line, If the month difference between current date and payment start date (reported date) is >=24 then list will be empty
        ##  since we only take first 24 payments
        # for eg. if month diff is 24, then we will multiply 24 times with 0, and while taking the first 24, we will only have string of zeros

        payment_history_lst = [('0'*month_diff+payment_hist)[:24]  for month_diff, payment_hist in payment_history_month_diff_lst if month_diff<24]
        
        # In below line, even after adding the missing month payments (0's) prior to available pattern, If len is less than 24 then we are adding 0's
        # at the end to make the complete payment pattern of 24 length
         
        payment_history_lst = [list(payment_hist+(24-len(payment_hist))*'0') if len(payment_hist)<24 else list(payment_hist) for payment_hist in payment_history_lst]
        
        payment_history_lst = [list(map(int, payment_hist)) for payment_hist in payment_history_lst]
        
        tl_rollup_dict1 = rollup_TL_cat_type_attr(trade_cat_lst, trade_open_cat_lst, trade_open_bal_lst, trade_open_limit_lst)
        tl_rollup_dict2 = rollup_TL_cat_type_attr(trade_type_lst, trade_open_type_lst, trade_open_bal_lst, trade_open_limit_lst, 1)
        tl_rollup_dict3 = rollup_TL_cat_type_attr(trade_debt_lst, trade_open_debt_lst, trade_open_bal_lst, trade_open_limit_lst, 2)
        tl_rollup_dict4 = rollup_TL_type_attr(trade_type_lst, date_diff_lst)
        tl_rollup_dict5 = rollup_TL_mort_emi_attr(trade_zip)
        tl_rollup_dict6 = rollup_TL_payment_history(payment_history_lst, trade_cat_lst, trade_bal_lst, trade_derogatory_lst, reported_dt_diff_lst)
        tl_rollup_dict7 = rollup_TL_repo_co_foreclosure(created_date, trade_reported_date_lst, trade_repo_co_foreclosure_lst)


        final_tl_rollup_dict = {**tl_rollup_dict1, **tl_rollup_dict2, **tl_rollup_dict3, **tl_rollup_dict4, **tl_rollup_dict5, **tl_rollup_dict6, **tl_rollup_dict7}
        # tradeline rollup ends

        # bankruptcy rollup
        bankruptcy_lst = [(bk['BK_Report_Date'], bk['BK_Chapter_Code'], bk['BK_Individual_Joint_Flag'], bk['BK_Paid_Date']) for bk in app_json['CDM']['Raw']['Applicants'][i]['BK']]

        bankruptcy_filed_date_lst = [val[0] for val in bankruptcy_lst]
        bankruptcy_chapter_code_lst = [val[1] for val in bankruptcy_lst]
        bankruptcy_IJ_flg_lst = [val[2] for val in bankruptcy_lst]
        bankruptcy_paid_date_lst = [val[3] for val in bankruptcy_lst]

        bankruptcy_month_diff_lst = [(created_date-datetime.strptime(filed_date,date_format)).days//30 for filed_date in bankruptcy_filed_date_lst]

        bankruptcy_paid_month_diff_lst = [(created_date-datetime.strptime(paid_date,date_format)).days/365 if paid_date else None for paid_date in bankruptcy_paid_date_lst]
        
        final_bk_rollup_dict = rollup_BK(bankruptcy_month_diff_lst, bankruptcy_IJ_flg_lst, bankruptcy_chapter_code_lst, bankruptcy_paid_month_diff_lst)
        # bankruptcy rollup ends

        # collection rollup
        collection_lst = [(collection['COL_Status'], collection['COL_Original_Amount'], collection['COL_Current_Balance'], collection['COL_Category'], collection['COL_Assign_Date']) for collection in app_json['CDM']['Raw']['Applicants'][i]['COL']]

        col_status_lst = [val[0] for val in collection_lst]
        col_amt_lst = [val[1] for val in collection_lst]
        col_is_medical_lst = [1 if val[3]=='Medical' else 0 for val in collection_lst]

        final_col_rollup_dict = rollup_COL(col_amt_lst, col_status_lst, col_is_medical_lst)
        # collection rollup ends

        # inquiry rollup
        inquiry_duped_lst = dedupe_inquiries(app_json['CDM']['Raw']['Applicants'][i]['INQ'], created_date)
        inquiry_duped_ddiff_lst = [inquiry['INQ_Days_Diff'] for inquiry in inquiry_duped_lst]
        
        inquiry_ddiff_lst = [(created_date-datetime.strptime(inq_dict['INQ_Date'], date_format)).days for inq_dict in app_json['CDM']['Raw']['Applicants'][i]['INQ']]
        
        final_inq_rollup_dict = {**rollup_INQ(inquiry_ddiff_lst) ,**rollup_INQ(inquiry_duped_ddiff_lst, duped=True)}

        final_inq_rollup_dict['INQ_Conversion_Rate_6m_no_Dedupe'] = round(final_tl_rollup_dict['TL_Count_6M_All_Trades']/final_inq_rollup_dict['INQ_Count_6m_no_Dedupe'], 3) if final_inq_rollup_dict['INQ_Count_6m_no_Dedupe']>0 else 0
        final_inq_rollup_dict['INQ_Conversion_Rate_12m_no_Dedupe'] = round(final_tl_rollup_dict['TL_Count_12M_All_Trades']/final_inq_rollup_dict['INQ_Count_12m_no_Dedupe'], 3) if final_inq_rollup_dict['INQ_Count_12m_no_Dedupe']>0 else 0

        final_inq_rollup_dict['INQ_Conversion_Rate_6m_with_Dedupe'] = round(final_tl_rollup_dict['TL_Count_6M_All_Trades']/final_inq_rollup_dict['INQ_Count_6m_with_Dedupe'], 3) if final_inq_rollup_dict['INQ_Count_6m_with_Dedupe']>0 else 0
        final_inq_rollup_dict['INQ_Conversion_Rate_12m_with_Dedupe'] = round(final_tl_rollup_dict['TL_Count_12M_All_Trades']/final_inq_rollup_dict['INQ_Count_12m_with_Dedupe'], 3) if final_inq_rollup_dict['INQ_Count_12m_with_Dedupe']>0 else 0

        # inquiry rollup ends
        app_json['CDM']['Rolled_Up']['Applicants'][i] = {**final_tl_rollup_dict, **final_bk_rollup_dict, **final_col_rollup_dict, **final_inq_rollup_dict} 
    
    return app_json



Secured = ['Secured_Loan', 'Auto', 'Mortgage']
Unsecured = ['Unsecured_Loan', 'Personal_Loan', 'Credit_Card', 'Credit_Line','Single_Payment_Loan' ]
NA = ['Unclassified', 'Student_Loan', 'Medical', 'Secured_Credit_Card','Charge_Account', 'Lease', 'Home_Equity', 'Utility', 'Debit_Card'  ]

def Calculate_Good_Payemnt(string):
    Good_Payment = 0
    star_count = string.count('*')
    if any(z in string for z in ["*","2","3","4"]):  # If payment pattern contain * or 2 or 3 or 4
        for j in range(len(string)):
            try:
                if string[j]=='4' and string[j+1] == '4':
                    Good_Payment+=1
            except:
                pass
            try:
                if string[j]=='3' and string[j+1] == '4':
                    Good_Payment+=2
            except:
                pass
            try:
                if string[j]=='2' and string[j+1] == '4':
                    Good_Payment+=3
            except:
                pass
            try:
                if string[j]=='*' and string[j+1] == '4':
                    Good_Payment+=3
            except:
                pass
            try:
                if string[j]=='3' and string[j+1] == '3':
                    Good_Payment+=1
            except:
                pass
            try:
                if string[j]=='2' and string[j+1] == '3':
                    Good_Payment+=2
            except:
                pass
            try:
                if string[j]=='*' and string[j+1] == '3':
                    Good_Payment+=2
            except:
                pass
            try:
                if string[j]=='2' and string[j+1] == '2':
                    Good_Payment+=1
            except:
                pass
            try:
                if string[j]=='*' and string[j+1] == '2':
                    Good_Payment+=1
            except:
                pass
    Total_Good_Payment = Good_Payment + star_count
    return Total_Good_Payment


def Month_Diff(date1,date2):
    if date1 != None and date2!= None:
        difference = relativedelta(date2, date1)
        months_difference = difference.months + (difference.years * 12)
        return months_difference
    else:
        return -99999
    

def New_Logic_Secured_Loan(Good_Payment, Pattern, TL_is_Repo_CO_Foreclosure):
    Score_On_Payment = 0
    Score_On_Payment += 0 if Good_Payment < 5 else 1 if Good_Payment < 13 else 2 if Good_Payment < 24 else 3
    
    Score_On_Disposition = 0
    if (any(k in [8,9,'8','9'] for k in Pattern) or TL_is_Repo_CO_Foreclosure==1):
        Score_On_Disposition-=3
    elif all(k not in [8,9,'8','9'] for k in Pattern) and TL_is_Repo_CO_Foreclosure != 1:
        Score_On_Disposition +=1
    else:
        pass
    
    return Score_On_Payment + Score_On_Disposition


def Rollup_Function(TL):
    Rollup = {}
    if TL not in [[],None]:
        # In CDM tradelines, there is a X character after 12 months, eg, "**********43X2***********", we are replacing it. 
        TL = [{**i,'Replaced_X_Payment_History_24m': '' if i['TL_Payment_History_24m'] == None else i['TL_Payment_History_24m'], # i['TL_Payment_History_24m'].replace('X',''),
                  'len_of_pp' : 0 if i['TL_Payment_History_24m'] in ['',None] else len(i['TL_Payment_History_24m'])  }for i in TL]
        TL = [{**i, 'good_payment' : 0 if i['Replaced_X_Payment_History_24m'] in ['',None] else Calculate_Good_Payemnt(i['Replaced_X_Payment_History_24m']) }for i in TL]
        TL = [{**i, 'Secured_Point':  New_Logic_Secured_Loan( \
            i['good_payment'],i['Replaced_X_Payment_History_24m'],i['TL_is_Repo_CO_Foreclosure']) \
              if i['TL_Category'] in Secured else None}for i in TL]
        
        TL_Rollup_Type = ''
        for i in TL:
            if i['TL_Category'] in Secured:
                if i['TL_High_Credit'] >=10000:
                    if i['TL_is_Closed']==0:
                        if i['good_payment'] >= 13:
                            if i['Replaced_X_Payment_History_24m'][-1] not in ['5','C','R'] and i['TL_is_Repo_CO_Foreclosure']!=1:
                                TL_Rollup_Type = 'Good'
                            else:
                                TL_Rollup_Type = 'Neutral'
                        else:
                            if any(k in i['Replaced_X_Payment_History_24m'] for k in ['5','C','R']) or i['TL_is_Repo_CO_Foreclosure']==1:
                                    TL_Rollup_Type = "Bad"
                            else:
                                TL_Rollup_Type = "Neutral"
                    else:
                        if i['good_payment'] >=24:
                                if i['Replaced_X_Payment_History_24m'][-1] not in ['5','C','R'] and i['TL_is_Repo_CO_Foreclosure']!=1:
                                    TL_Rollup_Type = 'Good'
                                else:
                                    TL_Rollup_Type = 'Neutral'    
                        else:
                            if any(k in i['Replaced_X_Payment_History_24m'] for k in ['5','C','R']) or i['TL_is_Repo_CO_Foreclosure']==1:
                                TL_Rollup_Type = 'Bad'
                            else:
                                TL_Rollup_Type = "Neutral"
                else:
                    if i['TL_is_Closed']==0:
                        if i['good_payment'] >=13 and i['TL_is_Repo_CO_Foreclosure']!=1:
                            TL_Rollup_Type = "Neutral"
                        else:
                            if any(k in i['Replaced_X_Payment_History_24m'] for k in ['5','C','R']) or i['TL_is_Repo_CO_Foreclosure']==1:
                                TL_Rollup_Type = "Bad"
                            else:
                                TL_Rollup_Type = "Neutral"
                        
                    else:
                        if i['good_payment'] >=24 and i['TL_is_Repo_CO_Foreclosure']!=1:
                            TL_Rollup_Type = "Neutral"
                        else:
                            if any(k in i['Replaced_X_Payment_History_24m'] for k in ['5','C','R']) or i['TL_is_Repo_CO_Foreclosure']==1:
                                TL_Rollup_Type = "Bad"
                            else:
                                TL_Rollup_Type = "Neutral"
                
            elif i['TL_Category'] in Unsecured:
                if i['Replaced_X_Payment_History_24m']=='':
                    TL_Rollup_Type = "NA"
                elif i['Replaced_X_Payment_History_24m'][0] not in ['5','C','R'] and i['TL_is_Repo_CO_Foreclosure']!=1:
                    TL_Rollup_Type = "Good"
                else:
                    TL_Rollup_Type = "Bad"
            else:
                TL_Rollup_Type = "NA"
            i.update({'TL_Rollup_Type':TL_Rollup_Type})
            
        Rollup['Secured_Good_TL'] = sum([1 if d['TL_Category'] in Secured and d['TL_Rollup_Type']=='Good' else 0 for d in TL])
        Rollup['Secured_Bad_TL'] = sum([1 if d['TL_Category'] in Secured and d['TL_Rollup_Type']=='Bad' else 0 for d in TL])
        Rollup['Secured_Neutral_TL'] = sum([1 if d['TL_Category'] in Secured and d['TL_Rollup_Type']=='Neutral' else 0 for d in TL])
        
        Rollup['Unsecured_Good_TL'] = sum([1 if d['TL_Category'] in Unsecured and d['TL_Rollup_Type']=='Good' else 0 for d in TL])
        Rollup['Unsecured_Bad_TL'] = sum([1 if d['TL_Category'] in Unsecured and d['TL_Rollup_Type']=='Bad' else 0 for d in TL])
        
        Rollup['Net_good_TL'] = sum([1 if d['TL_Category'] in Secured and d['TL_Rollup_Type']=='Good' else -1 if d['TL_Category'] in Secured and d['TL_Rollup_Type']=='Bad' else 0 for d in TL])
        Rollup['Per_Other_good_non_credit'] = 0 if (Rollup['Unsecured_Good_TL'] + Rollup['Unsecured_Bad_TL'])==0 else round((Rollup['Unsecured_Good_TL']/(Rollup['Unsecured_Good_TL'] + Rollup['Unsecured_Bad_TL']))*100,2)
        
        TL = [{**i,'first_delinquency_date':None if i['TL_LastActivityDate'] in ['',None] else datetime.strptime(i['TL_LastActivityDate'],"%Y-%m"),
                   'TL_Open_Date': None if i['TL_Open_Date'] in ['',None] else datetime.strptime(i['TL_Open_Date'],"%Y-%m-%d")} for i in TL]
        TL = [{**i,'Month_Diference': Month_Diff(i['TL_Open_Date'],i['first_delinquency_date'])} for i in TL]
        
        TL = [{**i,'Derog_3Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=3 and i['Month_Diference']!=-99999 else 0,
                   'Derog_6Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=6 and i['Month_Diference']!=-99999 else 0,
                   'Derog_9Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=9 and i['Month_Diference']!=-99999 else 0,
                   'Derog_12Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=12 and i['Month_Diference']!=-99999 else 0,
                   'Derog_18Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=18 and i['Month_Diference']!=-99999 else 0,
                   'Derog_24Mo': 1 if i['TL_is_Repo_CO_Foreclosure']==1 and i['Month_Diference']<=24 and i['Month_Diference']!=-99999 else 0
              } for i in TL]
        
        Rollup['Total_Positive_Secured_Tradeline'] = sum([0 if d['Secured_Point']==None else 1 if d['Secured_Point']>0 else 0 for d in TL ]) # Only for Secured TL's
        Rollup['Total_Good_Payments'] = sum([d['good_payment'] for d in TL ])  # For All TL's
        Rollup['New_Total_Secured_Point'] = sum([0 if d['Secured_Point']==None else d['Secured_Point'] for d in TL ])
        Rollup['Repo_CO_3Mo'] = 1 if sum([d['Derog_3Mo'] for d in TL ])>0 else 0
        Rollup['Repo_CO_6Mo'] = 1 if sum([d['Derog_6Mo'] for d in TL ])>0 else 0
        Rollup['Repo_CO_9Mo'] = 1 if sum([d['Derog_9Mo'] for d in TL ])>0 else 0
        Rollup['Repo_CO_12Mo'] = 1 if sum([d['Derog_12Mo'] for d in TL ])>0 else 0
        Rollup['Repo_CO_18Mo'] = 1 if sum([d['Derog_18Mo'] for d in TL ])>0 else 0
        Rollup['Repo_CO_24Mo'] = 1 if sum([d['Derog_24Mo'] for d in TL ])>0 else 0
    else:
        Rollup['Total_Positive_Secured_Tradeline'] = -99999
        Rollup['Total_Good_Payments'] = -99999
        Rollup['New_Total_Secured_Point'] = -99999
        Rollup['Secured_Good_TL'] = -99999 
        Rollup['Secured_Bad_TL'] = -99999
        Rollup['Secured_Neutral_TL'] = -99999
        Rollup['Unsecured_Good_TL'] = -99999
        Rollup['Unsecured_Bad_TL'] = -99999
        Rollup['Net_good_TL'] = -99999
        Rollup['Per_Other_good_non_credit'] = -99999
        Rollup['Repo_CO_3Mo'] = -99999
        Rollup['Repo_CO_6Mo'] = -99999
        Rollup['Repo_CO_9Mo'] = -99999
        Rollup['Repo_CO_12Mo'] = -99999
        Rollup['Repo_CO_18Mo'] = -99999
        Rollup['Repo_CO_24Mo'] = -99999
        
    return Rollup


def New_Rollup_Variables(CDM_App):
    len_of_applicant = len(CDM_App['CDM']['Raw']['Applicants'])

    for i in range(len_of_applicant):
        CDM_App['CDM']['Rolled_Up']['Applicants'][i].update(Rollup_Function(CDM_App['CDM']['Raw']['Applicants'][i]['TL']))

    return CDM_App

def Bureau_Rollup_output_Function(data):
    CDM_Converted = CDM_Transform_Raw_SC(data)
    CDM_Bureau_Rollup = CDM_Roll_Up(CDM_Converted)
    CDM_Bureau_New_Rollup = New_Rollup_Variables(CDM_Bureau_Rollup)

    # previous_bureau_output = {}  #  rollup_variables(data)
    # previous_bureau_output[0]['Subprime_Bureau_Vars'] =  CDM_Bureau_New_Rollup['CDM']['Rolled_Up']['Applicants'][0]
    # previous_bureau_output[1]['Subprime_Bureau_Vars'] =  CDM_Bureau_New_Rollup['CDM']['Rolled_Up']['Applicants'][1] if len(CDM_Bureau_New_Rollup['CDM']['Raw']['Applicants'])==2 else {}
    return CDM_Bureau_New_Rollup

feature_boundaries = {'TL_Ever_Flag_Cat_Credit_Card': [-np.inf, 0.5, np.inf],
 'TL_Count_Cat_Credit_Card': [-np.inf, 0.5, np.inf],
 'TL_Count_Open_Cat_Credit_Card': [-np.inf, 0.5, 1.5, np.inf],
 'TL_Total_Balance_Cat_Credit_Card': [-np.inf, 649.0, np.inf],
 'TL_Total_Limit_Cat_Credit_Card': [-np.inf, 700.5, np.inf],
 'TL_Utilization_Cat_Credit_Card': [-np.inf, 0.640603244, 0.972011209, np.inf],
 'TL_Ever_Flag_Cat_Auto': [-np.inf, 0.8435309114085404, np.inf],
 'TL_Count_Cat_Auto': [-np.inf, 1.5, np.inf],
 'TL_Count_Open_Cat_Auto': [-np.inf, 0.5, np.inf],
 'TL_Total_Balance_Cat_Auto': [-np.inf, 791.5, 17422.0, np.inf],
 'TL_Total_Limit_Cat_Auto': [-np.inf, 3201.0, np.inf],
 'TL_Utilization_Cat_Auto': [-np.inf, 0.856416285, 1.06776452, np.inf],
 'TL_Ever_Flag_Cat_Mortgage': [-np.inf, 0.5, np.inf],
 'TL_Count_Cat_Mortgage': [-np.inf, 0.5, np.inf],
 'TL_Count_Open_Cat_Mortgage': [-np.inf, 0.5, np.inf],
 'TL_Total_Balance_Cat_Mortgage': [-np.inf, 2116.5, np.inf],
 'TL_Total_Limit_Cat_Mortgage': [-np.inf, 500.0, np.inf],
 'TL_Utilization_Cat_Mortgage': [-np.inf, 0.756121397, np.inf],
 'TL_Ever_Flag_Cat_Personal_Loan': [-np.inf, 0.5, np.inf],
 'TL_Count_Cat_Personal_Loan': [-np.inf, 2.5, np.inf],
 'TL_Count_Open_Cat_Personal_Loan': [-np.inf, 0.5, np.inf],
 'TL_Total_Balance_Cat_Personal_Loan': [-np.inf, 1963.5, np.inf],
 'TL_Total_Limit_Cat_Personal_Loan': [-np.inf, 2170.0, np.inf],
 'TL_Utilization_Cat_Personal_Loan': [-np.inf,
  0.689822078,
  0.834205151,
  1.01691556,
  np.inf],
 'TL_Count_All_Trades': [-np.inf, 8.5, 26.5, np.inf],
 'TL_Count_Open_All_Trades': [-np.inf, 4.5, np.inf],
 'TL_Total_Balance_All_Trades': [-np.inf, 31459.0, 89124.5, np.inf],
 'TL_Total_Limit_All_Trades': [-np.inf, 26154.5, 78553.5, np.inf],
 'TL_Utilization_All_Trades': [-np.inf,
  0.860599279,
  0.924808145,
  0.999009132,
  np.inf],
 'TL_Open_Ratio_All_Trades': [-np.inf, 0.12, np.inf],
 'TL_Ever_Flag_Type_Installment': [-np.inf, 0.9823135755258127, np.inf],
 'TL_Count_Type_Installment': [-np.inf, 22.5, np.inf],
 'TL_Count_Open_Type_Installment': [-np.inf, 5.5, np.inf],
 'TL_Total_Balance_Type_Installment': [-np.inf, 28456.0, 89041.0, np.inf],
 'TL_Total_Limit_Type_Installment': [-np.inf, 27275.5, 78057.5, np.inf],
 'TL_Utilization_Type_Installment': [-np.inf, 0.897, np.inf],
 'TL_Ever_Flag_Type_Revolving': [-np.inf, 0.5, np.inf],
 'TL_Count_Type_Revolving': [-np.inf, 1.5, 5.5, np.inf],
 'TL_Count_Open_Type_Revolving': [-np.inf, 0.5, 2.5, np.inf],
 'TL_Total_Balance_Type_Revolving': [-np.inf, 648.5, np.inf],
 'TL_Total_Limit_Type_Revolving': [-np.inf, 660.5, 1783.5, 3505.0, np.inf],
 'TL_Utilization_Type_Revolving': [-np.inf, 0.93, 0.995, np.inf],
 'TL_Ever_Flag_Debt_Unsecured': [-np.inf, 0.5, np.inf],
 'TL_Count_Debt_Unsecured': [-np.inf, 1.5, np.inf],
 'TL_Count_Open_Debt_Unsecured': [-np.inf, 1.5, 2.5, np.inf],
 'TL_Total_Balance_Debt_Unsecured': [-np.inf, 655.5, np.inf],
 'TL_Total_Limit_Debt_Unsecured': [-np.inf, 700.5, np.inf],
 'TL_Utilization_Debt_Unsecured': [-np.inf, 0.663, np.inf],
 'TL_Ever_Flag_Debt_Secured': [-np.inf, 0.5, np.inf],
 'TL_Count_Debt_Secured': [-np.inf, 0.5, 2.5, np.inf],
 'TL_Count_Open_Debt_Secured': [-np.inf, 0.5, np.inf],
 'TL_Total_Balance_Debt_Secured': [-np.inf, 212.5, np.inf],
 'TL_Total_Limit_Debt_Secured': [-np.inf, 1006.5, np.inf],
 'TL_Utilization_Debt_Secured': [-np.inf,
  0.611419439,
  0.822072148,
  0.984792054,
  np.inf],
 'TL_Count_6M_All_Trades': [-np.inf, 0.568674314850223, np.inf],
 'TL_Count_12M_All_Trades': [-np.inf, 2.5, np.inf],
 'TL_Count_24M_All_Trades': [-np.inf, 3.5, np.inf],
 'TL_Months_since_First_Type_Installment': [-np.inf, 77.5, 158.5, np.inf],
 'TL_Months_since_Recent_Type_Installment': [-np.inf, 3.5, 65.5, np.inf],
 'TL_Months_since_First_Type_Revolving': [-np.inf, 175.5, np.inf],
 'TL_Months_since_Recent_Type_Revolving': [-np.inf, 19.5, np.inf],
 'TL_Months_since_First_All_Trades': [-np.inf, 117.5, 157.5, np.inf],
 'TL_Months_since_Recent_All_Trades': [-np.inf, 2.5, np.inf],
 'TL_Type_is_First_Installment': [-np.inf, 0.5, np.inf],
 'TL_Type_is_First_Revolving': [-np.inf, 0.5, np.inf],
 'TL_Type_is_Recent_Installment': [-np.inf, 0.5, np.inf],
 'TL_Type_is_Recent_Revolving': [-np.inf, 0.5, np.inf],
 'TL_Delinquency_is_Delinquent_24m': [-np.inf, 0.9463459759481961, np.inf],
 'TL_Delinquency_Months_since_First': [-np.inf, 17.6186401480111, np.inf],
 'TL_Delinquency_Months_since_Recent': [-np.inf, 11.5, np.inf],
 'TL_Delinquency_30dpd_Count_24m': [-np.inf, 15.5, np.inf],
 'TL_Delinquency_60dpd_Count_24m': [-np.inf, 1.5, np.inf],
 'TL_Delinquency_90dpd_Count_24m': [-np.inf, 0.5, np.inf],
 'TL_Delinquency_120dpd_Count_24m': [-np.inf, 2.5, np.inf],
 'TL_Delinquency_Count_6m': [-np.inf, 7.5, np.inf],
 'TL_Delinquency_Count_12m': [-np.inf, 15.5, np.inf],
 'TL_Delinquency_Count_24m': [-np.inf, 30.5, np.inf],
 'TL_Delinquency_Count_6_12m': [-np.inf, 10.5, np.inf],
 'TL_Delinquency_Max_level_6m': [-np.inf, 2.5, np.inf],
 'TL_Delinquency_Max_level_12m': [-np.inf, 3.215309898242368, np.inf],
 'TL_Delinquency_Max_level_24m': [-np.inf, 2.5, 5.5, np.inf],
 'TL_Delinquency_Max_level_6m_12m': [-np.inf, 4.5, np.inf],
 'TL_Delinquency_Max_level_Recent': [-np.inf, 2.5, 5.5, np.inf],
 'TL_Delinquency_Ratio_24m': [-np.inf, 0.683333337, np.inf],
 'TL_Delinquency_Max_Balance_Auto_Mortgage_Curr': [-np.inf,
  1775.0910685805422,
  np.inf],
 'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_Curr': [-np.inf, 498.0, np.inf],
 'TL_Delinquency_Max_Balance_Auto_Mortgage_12m': [-np.inf,
  2389.2099376897268,
  np.inf],
 'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_12m': [-np.inf, 4773.5, np.inf],
 'TL_Delinquency_Total_Derogatory_Balance_13m_36m': [-np.inf, 306.5, np.inf],
 'repo_co_foreclosure_12mts_flag': [-np.inf, 0.5, np.inf],
 'repo_co_foreclosure_24mts_flag': [-np.inf, 0.5, np.inf],
 'repo_co_foreclosure_60mts_flag': [-np.inf, 0.5, np.inf],
 'BK_Count_Total_6m': [-np.inf, 0.09834368530020704, np.inf],
 'BK_Count_Total_12m': [-np.inf, 0.5, np.inf],
 'BK_Count_Total_24m': [-np.inf, 0.5, np.inf],
 'BK_Count_Total_60m': [-np.inf, 0.7370600414078675, np.inf],
 'BK_Count_Individual_6m': [-np.inf, 0.07039337474120083, np.inf],
 'BK_Count_Individual_12m': [-np.inf, 0.5, np.inf],
 'BK_Count_Individual_24m': [-np.inf, 0.5, np.inf],
 'BK_Count_Individual_60m': [-np.inf, 0.5300207039337475, np.inf],
 'BK_Count_Joint_6m': [-np.inf, 0.027950310559006212, np.inf],
 'BK_Count_Joint_12m': [-np.inf, 0.057971014492753624, np.inf],
 'BK_Count_Joint_24m': [-np.inf, 0.09834368530020704, np.inf],
 'BK_Count_Joint_60m': [-np.inf, 0.2070393374741201, np.inf],
 'BK_is_Chapter_7_13': [-np.inf, 0.0, np.inf],
 'BK_3y': [-np.inf, 0.5548654244306418, np.inf],
 'BK_disch_wo_date': [-np.inf, 0.0, np.inf],
 'BK_ever': [-np.inf, 0.5, np.inf],
 'COL_Count_Ever': [-np.inf, 1.5, 3.5, 7.5, np.inf],
 'COL_Count_Not_Paid_Ever': [-np.inf, 1.5, 5.5, np.inf],
 'COL_Count_Paid_Ever': [-np.inf, 0.5, np.inf],
 'COL_Amount': [-np.inf, 1862.0, 6092.5, np.inf],
 'COL_Amount_Unpaid': [-np.inf, 1388.0, 1945.5, np.inf],
 'COL_Amount_NonMedical': [-np.inf, 780.5, 1406.0, np.inf],
 'COL_is_NonMedical': [-np.inf, 0.5, np.inf],
 'INQ_Count_1m_with_Dedupe': [-np.inf, 1.5, np.inf],
 'INQ_Count_2m_with_Dedupe': [-np.inf, 0.5, 1.5, 2.5, np.inf],
 'INQ_Count_3m_with_Dedupe': [-np.inf, 1.5, 2.5, np.inf],
 'INQ_Count_6m_with_Dedupe': [-np.inf, 0.5, 2.5, 3.5, np.inf],
 'INQ_Count_12m_with_Dedupe': [-np.inf, 2.5, 5.5, np.inf],
 'INQ_Count_24m_with_Dedupe': [-np.inf, 1.5, 7.5, 11.5, np.inf],
 'INQ_Percentage_1m_to_3m_with_Dedupe': [-np.inf, 0.46450001, np.inf],
 'INQ_Percentage_3m_to_6m_with_Dedupe': [-np.inf, 0.354000002, np.inf],
 'INQ_Percentage_3m_to_12m_with_Dedupe': [-np.inf, 0.320500016, np.inf],
 'INQ_Percentage_6m_to_12m_with_Dedupe': [-np.inf, 0.210999995, 0.541499972, np.inf],
 'INQ_Percentage_6m_to_Ever_with_Dedupe': [-np.inf, 0.0575, np.inf],
 'INQ_since_Recent_Days_with_Dedupe': [-np.inf, 64.5, 148.5, np.inf],
 'INQ_since_Recent_Months_with_Dedupe': [-np.inf, 1.5, 4.5, np.inf],
 'INQ_Conversion_Rate_6m_with_Dedupe': [-np.inf, 0.731999993, np.inf],
 'INQ_Conversion_Rate_12m_with_Dedupe': [-np.inf, 0.317, np.inf],
 'Secured_Good_TL': [-np.inf, 0.5, np.inf],
 'Secured_Bad_TL': [-np.inf, 0.5, np.inf],
 'Unsecured_Good_TL': [-np.inf, 1.5, np.inf],
 'Unsecured_Bad_TL': [-np.inf, 0.5, np.inf],
 'Net_good_TL': [-np.inf, -0.5, np.inf],
 'Per_Other_good_non_credit': [-np.inf, 38.75, np.inf],
 'Total_Positive_Secured_Tradeline': [-np.inf, 2.5, np.inf],
 'Total_Good_Payments': [-np.inf, 68.5, np.inf],
 'New_Total_Secured_Point': [-np.inf, 2.5, 5.5, np.inf],
 'Repo_CO_6Mo': [-np.inf, 0.5, np.inf],
 'Repo_CO_18Mo': [-np.inf, 0.5, np.inf]}

feature_bins = {'TL_Ever_Flag_Cat_Credit_Card': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Cat_Credit_Card': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Open_Cat_Credit_Card': ['[-inf, 0.5)', '[0.5, 1.5)', '[1.5, inf)'],
 'TL_Total_Balance_Cat_Credit_Card': ['[-inf, 649.0)', '[649.0, inf)'],
 'TL_Total_Limit_Cat_Credit_Card': ['[-inf, 700.5)', '[700.5, inf)'],
 'TL_Utilization_Cat_Credit_Card': ['[-inf, 0.641)',
  '[0.641, 0.972)',
  '[0.972, inf)'],
 'TL_Ever_Flag_Cat_Auto': ['[-inf, 0.844)', '[0.844, inf)'],
 'TL_Count_Cat_Auto': ['[-inf, 1.5)', '[1.5, inf)'],
 'TL_Count_Open_Cat_Auto': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Total_Balance_Cat_Auto': ['[-inf, 791.5)',
  '[791.5, 17422.0)',
  '[17422.0, inf)'],
 'TL_Total_Limit_Cat_Auto': ['[-inf, 3201.0)', '[3201.0, inf)'],
 'TL_Utilization_Cat_Auto': ['[-inf, 0.856)',
  '[0.856, 1.068)',
  '[1.068, inf)'],
 'TL_Ever_Flag_Cat_Mortgage': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Cat_Mortgage': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Open_Cat_Mortgage': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Total_Balance_Cat_Mortgage': ['[-inf, 2116.5)', '[2116.5, inf)'],
 'TL_Total_Limit_Cat_Mortgage': ['[-inf, 500.0)', '[500.0, inf)'],
 'TL_Utilization_Cat_Mortgage': ['[-inf, 0.756)', '[0.756, inf)'],
 'TL_Ever_Flag_Cat_Personal_Loan': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Cat_Personal_Loan': ['[-inf, 2.5)', '[2.5, inf)'],
 'TL_Count_Open_Cat_Personal_Loan': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Total_Balance_Cat_Personal_Loan': ['[-inf, 1963.5)', '[1963.5, inf)'],
 'TL_Total_Limit_Cat_Personal_Loan': ['[-inf, 2170.0)', '[2170.0, inf)'],
 'TL_Utilization_Cat_Personal_Loan': ['[-inf, 0.69)',
  '[0.69, 0.834)',
  '[0.834, 1.017)',
  '[1.017, inf)'],
 'TL_Count_All_Trades': ['[-inf, 8.5)', '[8.5, 26.5)', '[26.5, inf)'],
 'TL_Count_Open_All_Trades': ['[-inf, 4.5)', '[4.5, inf)'],
 'TL_Total_Balance_All_Trades': ['[-inf, 31459.0)',
  '[31459.0, 89124.5)',
  '[89124.5, inf)'],
 'TL_Total_Limit_All_Trades': ['[-inf, 26154.5)',
  '[26154.5, 78553.5)',
  '[78553.5, inf)'],
 'TL_Utilization_All_Trades': ['[-inf, 0.861)',
  '[0.861, 0.925)',
  '[0.925, 0.999)',
  '[0.999, inf)'],
 'TL_Open_Ratio_All_Trades': ['[-inf, 0.12)', '[0.12, inf)'],
 'TL_Ever_Flag_Type_Installment': ['[-inf, 0.982)', '[0.982, inf)'],
 'TL_Count_Type_Installment': ['[-inf, 22.5)', '[22.5, inf)'],
 'TL_Count_Open_Type_Installment': ['[-inf, 5.5)', '[5.5, inf)'],
 'TL_Total_Balance_Type_Installment': ['[-inf, 28456.0)',
  '[28456.0, 89041.0)',
  '[89041.0, inf)'],
 'TL_Total_Limit_Type_Installment': ['[-inf, 27275.5)',
  '[27275.5, 78057.5)',
  '[78057.5, inf)'],
 'TL_Utilization_Type_Installment': ['[-inf, 0.897)', '[0.897, inf)'],
 'TL_Ever_Flag_Type_Revolving': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Type_Revolving': ['[-inf, 1.5)', '[1.5, 5.5)', '[5.5, inf)'],
 'TL_Count_Open_Type_Revolving': ['[-inf, 0.5)', '[0.5, 2.5)', '[2.5, inf)'],
 'TL_Total_Balance_Type_Revolving': ['[-inf, 648.5)', '[648.5, inf)'],
 'TL_Total_Limit_Type_Revolving': ['[-inf, 660.5)',
  '[660.5, 1783.5)',
  '[1783.5, 3505.0)',
  '[3505.0, inf)'],
 'TL_Utilization_Type_Revolving': ['[-inf, 0.93)',
  '[0.93, 0.995)',
  '[0.995, inf)'],
 'TL_Ever_Flag_Debt_Unsecured': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Debt_Unsecured': ['[-inf, 1.5)', '[1.5, inf)'],
 'TL_Count_Open_Debt_Unsecured': ['[-inf, 1.5)', '[1.5, 2.5)', '[2.5, inf)'],
 'TL_Total_Balance_Debt_Unsecured': ['[-inf, 655.5)', '[655.5, inf)'],
 'TL_Total_Limit_Debt_Unsecured': ['[-inf, 700.5)', '[700.5, inf)'],
 'TL_Utilization_Debt_Unsecured': ['[-inf, 0.663)', '[0.663, inf)'],
 'TL_Ever_Flag_Debt_Secured': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Count_Debt_Secured': ['[-inf, 0.5)', '[0.5, 2.5)', '[2.5, inf)'],
 'TL_Count_Open_Debt_Secured': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Total_Balance_Debt_Secured': ['[-inf, 212.5)', '[212.5, inf)'],
 'TL_Total_Limit_Debt_Secured': ['[-inf, 1006.5)', '[1006.5, inf)'],
 'TL_Utilization_Debt_Secured': ['[-inf, 0.611)',
  '[0.611, 0.822)',
  '[0.822, 0.985)',
  '[0.985, inf)'],
 'TL_Count_6M_All_Trades': ['[-inf, 0.569)', '[0.569, inf)'],
 'TL_Count_12M_All_Trades': ['[-inf, 2.5)', '[2.5, inf)'],
 'TL_Count_24M_All_Trades': ['[-inf, 3.5)', '[3.5, inf)'],
 'TL_Months_since_First_Type_Installment': ['[-inf, 77.5)',
  '[77.5, 158.5)',
  '[158.5, inf)'],
 'TL_Months_since_Recent_Type_Installment': ['[-inf, 3.5)',
  '[3.5, 65.5)',
  '[65.5, inf)'],
 'TL_Months_since_First_Type_Revolving': ['[-inf, 175.5)', '[175.5, inf)'],
 'TL_Months_since_Recent_Type_Revolving': ['[-inf, 19.5)', '[19.5, inf)'],
 'TL_Months_since_First_All_Trades': ['[-inf, 117.5)',
  '[117.5, 157.5)',
  '[157.5, inf)'],
 'TL_Months_since_Recent_All_Trades': ['[-inf, 2.5)', '[2.5, inf)'],
 'TL_Type_is_First_Installment': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Type_is_First_Revolving': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Type_is_Recent_Installment': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Type_is_Recent_Revolving': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Delinquency_is_Delinquent_24m': ['[-inf, 0.946)', '[0.946, inf)'],
 'TL_Delinquency_Months_since_First': ['[-inf, 17.619)', '[17.619, inf)'],
 'TL_Delinquency_Months_since_Recent': ['[-inf, 11.5)', '[11.5, inf)'],
 'TL_Delinquency_30dpd_Count_24m': ['[-inf, 15.5)', '[15.5, inf)'],
 'TL_Delinquency_60dpd_Count_24m': ['[-inf, 1.5)', '[1.5, inf)'],
 'TL_Delinquency_90dpd_Count_24m': ['[-inf, 0.5)', '[0.5, inf)'],
 'TL_Delinquency_120dpd_Count_24m': ['[-inf, 2.5)', '[2.5, inf)'],
 'TL_Delinquency_Count_6m': ['[-inf, 7.5)', '[7.5, inf)'],
 'TL_Delinquency_Count_12m': ['[-inf, 15.5)', '[15.5, inf)'],
 'TL_Delinquency_Count_24m': ['[-inf, 30.5)', '[30.5, inf)'],
 'TL_Delinquency_Count_6_12m': ['[-inf, 10.5)', '[10.5, inf)'],
 'TL_Delinquency_Max_level_6m': ['[-inf, 2.5)', '[2.5, inf)'],
 'TL_Delinquency_Max_level_12m': ['[-inf, 3.215)', '[3.215, inf)'],
 'TL_Delinquency_Max_level_24m': ['[-inf, 2.5)', '[2.5, 5.5)', '[5.5, inf)'],
 'TL_Delinquency_Max_level_6m_12m': ['[-inf, 4.5)', '[4.5, inf)'],
 'TL_Delinquency_Max_level_Recent': ['[-inf, 2.5)',
  '[2.5, 5.5)',
  '[5.5, inf)'],
 'TL_Delinquency_Ratio_24m': ['[-inf, 0.683)', '[0.683, inf)'],
 'TL_Delinquency_Max_Balance_Auto_Mortgage_Curr': ['[-inf, 1775.091)',
  '[1775.091, inf)'],
 'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_Curr': ['[-inf, 498.0)',
  '[498.0, inf)'],
 'TL_Delinquency_Max_Balance_Auto_Mortgage_12m': ['[-inf, 2389.21)',
  '[2389.21, inf)'],
 'TL_Delinquency_Max_Balance_Non_Auto_Mortgage_12m': ['[-inf, 4773.5)',
  '[4773.5, inf)'],
 'TL_Delinquency_Total_Derogatory_Balance_13m_36m': ['[-inf, 306.5)',
  '[306.5, inf)'],
 'repo_co_foreclosure_12mts_flag': ['[-inf, 0.5)', '[0.5, inf)'],
 'repo_co_foreclosure_24mts_flag': ['[-inf, 0.5)', '[0.5, inf)'],
 'repo_co_foreclosure_60mts_flag': ['[-inf, 0.5)', '[0.5, inf)'],
 'BK_Count_Total_6m': ['[-inf, 0.0983)', '[0.0983, inf)'],
 'BK_Count_Total_12m': ['[-inf, 0.5)', '[0.5, inf)'],
 'BK_Count_Total_24m': ['[-inf, 0.5)', '[0.5, inf)'],
 'BK_Count_Total_60m': ['[-inf, 0.737)', '[0.737, inf)'],
 'BK_Count_Individual_6m': ['[-inf, 0.0704)', '[0.0704, inf)'],
 'BK_Count_Individual_12m': ['[-inf, 0.5)', '[0.5, inf)'],
 'BK_Count_Individual_24m': ['[-inf, 0.5)', '[0.5, inf)'],
 'BK_Count_Individual_60m': ['[-inf, 0.53)', '[0.53, inf)'],
 'BK_Count_Joint_6m': ['[-inf, 0.028)', '[0.028, inf)'],
 'BK_Count_Joint_12m': ['[-inf, 0.058)', '[0.058, inf)'],
 'BK_Count_Joint_24m': ['[-inf, 0.0983)', '[0.0983, inf)'],
 'BK_Count_Joint_60m': ['[-inf, 0.207)', '[0.207, inf)'],
 'BK_is_Chapter_7_13': ['[-inf, 0.0)', '[0.0, inf)'], # ['[0.0, inf)'],
 'BK_3y': ['[-inf, 0.555)', '[0.555, inf)'],
 'BK_disch_wo_date': ['[-inf, 0.0)', '[0.0, inf)'] , # ['[0.0, inf)'],
 'BK_ever': ['[-inf, 0.5)', '[0.5, inf)'],
 'COL_Count_Ever': ['[-inf, 1.5)', '[1.5, 3.5)', '[3.5, 7.5)', '[7.5, inf)'],
 'COL_Count_Not_Paid_Ever': ['[-inf, 1.5)', '[1.5, 5.5)', '[5.5, inf)'],
 'COL_Count_Paid_Ever': ['[-inf, 0.5)', '[0.5, inf)'],
 'COL_Amount': ['[-inf, 1862.0)', '[1862.0, 6092.5)', '[6092.5, inf)'],
 'COL_Amount_Unpaid': ['[-inf, 1388.0)', '[1388.0, 1945.5)', '[1945.5, inf)'],
 'COL_Amount_NonMedical': ['[-inf, 780.5)',
  '[780.5, 1406.0)',
  '[1406.0, inf)'],
 'COL_is_NonMedical': ['[-inf, 0.5)', '[0.5, inf)'],
 'INQ_Count_1m_with_Dedupe': ['[-inf, 1.5)', '[1.5, inf)'],
 'INQ_Count_2m_with_Dedupe': ['[-inf, 0.5)',
  '[0.5, 1.5)',
  '[1.5, 2.5)',
  '[2.5, inf)'],
 'INQ_Count_3m_with_Dedupe': ['[-inf, 1.5)', '[1.5, 2.5)', '[2.5, inf)'],
 'INQ_Count_6m_with_Dedupe': ['[-inf, 0.5)',
  '[0.5, 2.5)',
  '[2.5, 3.5)',
  '[3.5, inf)'],
 'INQ_Count_12m_with_Dedupe': ['[-inf, 2.5)', '[2.5, 5.5)', '[5.5, inf)'],
 'INQ_Count_24m_with_Dedupe': ['[-inf, 1.5)',
  '[1.5, 7.5)',
  '[7.5, 11.5)',
  '[11.5, inf)'],
 'INQ_Percentage_1m_to_3m_with_Dedupe': ['[-inf, 0.465)', '[0.465, inf)'],
 'INQ_Percentage_3m_to_6m_with_Dedupe': ['[-inf, 0.354)', '[0.354, inf)'],
 'INQ_Percentage_3m_to_12m_with_Dedupe': ['[-inf, 0.321)', '[0.321, inf)'],
 'INQ_Percentage_6m_to_12m_with_Dedupe': ['[-inf, 0.211)',
  '[0.211, 0.541)',
  '[0.541, inf)'],
 'INQ_Percentage_6m_to_Ever_with_Dedupe': ['[-inf, 0.0575)', '[0.0575, inf)'],
 'INQ_since_Recent_Days_with_Dedupe': ['[-inf, 64.5)',
  '[64.5, 148.5)',
  '[148.5, inf)'],
 'INQ_since_Recent_Months_with_Dedupe': ['[-inf, 1.5)',
  '[1.5, 4.5)',
  '[4.5, inf)'],
 'INQ_Conversion_Rate_6m_with_Dedupe': ['[-inf, 0.732)', '[0.732, inf)'],
 'INQ_Conversion_Rate_12m_with_Dedupe': ['[-inf, 0.317)', '[0.317, inf)'],
 'Secured_Good_TL': ['[-inf, 0.5)', '[0.5, inf)'],
 'Secured_Bad_TL': ['[-inf, 0.5)', '[0.5, inf)'],
 'Unsecured_Good_TL': ['[-inf, 1.5)', '[1.5, inf)'],
 'Unsecured_Bad_TL': ['[-inf, 0.5)', '[0.5, inf)'],
 'Net_good_TL': ['[-inf, -0.5)', '[-0.5, inf)'],
 'Per_Other_good_non_credit': ['[-inf, 38.75)', '[38.75, inf)'],
 'Total_Positive_Secured_Tradeline': ['[-inf, 2.5)', '[2.5, inf)'],
 'Total_Good_Payments': ['[-inf, 68.5)', '[68.5, inf)'],
 'New_Total_Secured_Point': ['[-inf, 2.5)', '[2.5, 5.5)', '[5.5, inf)'],
 'Repo_CO_6Mo': ['[-inf, 0.5)', '[0.5, inf)'],
 'Repo_CO_18Mo': ['[-inf, 0.5)', '[0.5, inf)']}

def binning_function(bureau_data):
    bureau_data = {key : item  for key,item in bureau_data.items()}
    bureau_data = {key : item for key, item in bureau_data.items() if key in feature_boundaries}
    bin_indicies_for_bureau_data = {key : (np.digitize([value],feature_boundaries[key], right=False)[0] if (value != -99999) and (value != None) else -99999) for key,value in bureau_data.items()}
    binned_bureau_data = {key: (feature_bins[key][value - 1] if value != -99999 and value!= None else '[-99999]') for key, value in bin_indicies_for_bureau_data.items()}
    return binned_bureau_data


def combined_function(input_data):
        binned_data = binning_function(input_data)
        return binned_data

def Final_Function(data):
    result = Bureau_Rollup_output_Function(data)
    result['CDM']['Binned_Vars'] = {}
    result['CDM']['Binned_Vars']['Applicants'] = []

    for i in range(len(result['CDM']['Raw']['Applicants'])):
        applicant = {}
        applicant = combined_function(result['CDM']['Rolled_Up']['Applicants'][i])
        result['CDM']['Binned_Vars']['Applicants'].append(applicant)

    return result['CDM']['Binned_Vars']

# with open('application_676f1202807eb23150583016.json','r') as f:
#     input_data = json.load(f)   


# output = Final_Function(input_data['sources']['values']['700Credit_App'])

# with open('Test_output.json','w') as f:
#     json.dump(output,f)