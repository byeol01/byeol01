from flask import Flask, jsonify
from flask_cors import CORS
import pandas as pd
import numpy as np
import lightgbm as lgb
import datetime
import glob
import os

app = Flask(__name__)
CORS(app)  # CORS 설정 추가

lgbm_wqi_model = None
lgbm_tci_model = None
wqi_thresholds = {}

def initialize_models_and_thresholds():
    global lgbm_wqi_model, lgbm_tci_model, wqi_thresholds
    
    # 데이터 파일 경로 설정
    data_path = os.path.join(os.path.dirname(__file__))
    wqi_file_path = os.path.join(data_path, 'WQI_v3_final_result.csv')
    
    try:
        df_hist_wqi = pd.read_csv(wqi_file_path, index_col=0, parse_dates=True, encoding='utf-8')
    except FileNotFoundError:
        print(f"오류: {wqi_file_path}를 찾을 수 없습니다. backend 폴더에 파일이 있는지 확인하세요.")
        return

    df_hist_wqi['hour'] = df_hist_wqi.index.hour
    df_hist_wqi['dayofweek'] = df_hist_wqi.index.dayofweek
    df_hist_wqi['month'] = df_hist_wqi.index.month
    df_hist_wqi['year'] = df_hist_wqi.index.year
    for h in [24, 48, 72]:
        df_hist_wqi[f'wqi_lag_{h}h'] = df_hist_wqi['WQI_v3'].shift(h)
    features_wqi = ['hour', 'dayofweek', 'month', 'year'] + [f'wqi_lag_{h}h' for h in [24, 48, 72]] + ['기온', '강수량', '풍속', '습도']
    target_wqi = 'WQI_v3'
    train_df_wqi = df_hist_wqi.dropna(subset=features_wqi)
    X_train_wqi, y_train_wqi = train_df_wqi[features_wqi], train_df_wqi[target_wqi]
    lgbm_wqi_model = lgb.LGBMRegressor(random_state=42).fit(X_train_wqi, y_train_wqi)
    print(" * WQI 예측 모델 학습 완료.")
    
    wqi_historical_data = df_hist_wqi['WQI_v3'].dropna()
    wqi_thresholds = {
        '매우좋음_기준': np.percentile(wqi_historical_data, 90),
        '좋음_기준': np.percentile(wqi_historical_data, 70),
        '보통_기준': np.percentile(wqi_historical_data, 30)
    }
    print(" * WQI 등급 경계값 계산 완료.")

    tci_files = glob.glob(os.path.join(data_path, '*관광기후지수.csv'))
    if not tci_files:
        print("경고: '*관광기후지수.csv' 파일을 찾을 수 없습니다. TCI 모델 학습을 건너뜁니다.")
        lgbm_tci_model = None # 모델을 None으로 설정
    else:
        tci_df = pd.concat([pd.read_csv(f, encoding='utf-8') for f in tci_files], ignore_index=True)
        tci_df['tm'] = pd.to_datetime(tci_df['tm'])
        tci_df.set_index('tm', inplace=True)
        tci_df.sort_index(inplace=True)
        weather_hourly_df = pd.read_csv(wqi_file_path, index_col=0, parse_dates=True, encoding='utf-8')
        weather_cols = ['기온', '강수량', '풍속', '습도']
        agg_funs = {'기온': 'mean', '강수량': 'sum', '풍속': 'mean', '습도': 'mean'}
        weather_daily_df = weather_hourly_df[weather_cols].resample('D').agg(agg_funs)
        weather_daily_df.columns = ['기온_평균', '강수량_합계', '풍속_평균', '습도_평균']
        merged_df = pd.merge(tci_df[['kmaTci']], weather_daily_df, left_index=True, right_index=True, how='inner')
        merged_df['dayofweek'] = merged_df.index.dayofweek
        merged_df['month'] = merged_df.index.month
        merged_df['year'] = merged_df.index.year
        merged_df['dayofyear'] = merged_df.index.dayofyear
        for d in [1, 2, 7]:
            merged_df[f'tci_lag_{d}d'] = merged_df['kmaTci'].shift(d)
        merged_df.dropna(inplace=True)
        features_tci = ['기온_평균', '강수량_합계', '풍속_평균', '습도_평균', 'dayofweek', 'month', 'year', 'dayofyear'] + [f'tci_lag_{d}d' for d in [1, 2, 7]]
        target_tci = 'kmaTci'
        X_train_full, y_train_full = merged_df[features_tci], merged_df[target_tci]
        lgbm_tci_model = lgb.LGBMRegressor(random_state=42).fit(X_train_full, y_train_full)
        print(" * TCI 예측 모델 학습 완료.")

def assign_wqi_grade(wqi_value):
    if not wqi_thresholds: return '데이터 없음'
    if wqi_value >= wqi_thresholds['매우좋음_기준']: return '매우좋음'
    elif wqi_value >= wqi_thresholds['좋음_기준']: return '좋음'
    elif wqi_value >= wqi_thresholds['보통_기준']: return '보통'
    else: return '나쁨'

def assign_tci_grade(tci_value):
    if tci_value >= 0.35: return '매우좋음'
    elif tci_value >= 0.1: return '좋음'
    elif tci_value >= -0.25: return '보통'
    else: return '나쁨'

@app.route('/predict_wqi', methods=['GET'])
def get_wqi_forecast():
    if lgbm_wqi_model is None:
        return jsonify({"error": "WQI model is not initialized."}), 500
    
    data_path = os.path.join(os.path.dirname(__file__))
    wqi_file_path = os.path.join(data_path, 'WQI_v3_final_result.csv')
    df_hist = pd.read_csv(wqi_file_path, index_col=0, parse_dates=True, encoding='utf-8')
    features = ['hour', 'dayofweek', 'month', 'year'] + [f'wqi_lag_{h}h' for h in [24, 48, 72]] + ['기온', '강수량', '풍속', '습도']
    start_date = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime('%Y-%m-%d 00:00')
    forecast_dates = pd.date_range(start=start_date, periods=72, freq='h')
    기온=[24,24,24,23,23,23,23,23,23,23,24,25,26,26,28,28,28,28,27,27,25,25,24,24,24,24,23,23,23,23,23,23,23,23,24,25,27,27,27,28,28,27,26,26,24,22,21,21,20,19,19,19,18,18,18,18,18,20,22,23,25,26,27,28,29,28,27,26,24,22,22,21,20,20]
    예상강수량=[0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.5,0.5,0.8,0.5,0.0,0.0,0.0,1.7,2.1,2.2,6.5,6.6,5.7,5.9,9.8,9.1,0.8,0.8,0.5,0.8,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0]
    풍속=[1,1,1,1,1,2,2,2,2,2,2,3,3,4,3,4,4,3,3,3,3,3,3,3,3,1,3,2,1,1,0,1,1,1,0,1,1,2,2,2,2,1,0,1,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,2,1,1,2,1,0,1,1,1,1,3,2,2]
    습도=[90,90,90,90,90,95,90,95,95,95,90,90,85,85,80,75,75,70,75,75,80,85,90,90,90,90,90,95,95,95,95,90,95,90,85,75,65,55,55,50,50,55,60,65,75,80,85,85,90,90,95,95,95,95,95,95,95,85,80,70,55,50,45,45,45,45,50,60,70,75,80,80,80,85]
    future_df = pd.DataFrame({'기온': 기온[:72], '강수량': 예상강수량[:72], '풍속': 풍속[:72], '습도': 습도[:72]}, index=forecast_dates)
    full_df = pd.concat([df_hist, future_df], sort=True)
    full_df['hour'] = full_df.index.hour
    full_df['dayofweek'] = full_df.index.dayofweek
    full_df['month'] = full_df.index.month
    full_df['year'] = full_df.index.year
    for h in [24, 48, 72]: full_df[f'wqi_lag_{h}h'] = full_df['WQI_v3'].shift(h)
    X_future = full_df.loc[future_df.index][features].fillna(method='ffill')
    predictions = lgbm_wqi_model.predict(X_future)
    df_prediction = pd.DataFrame(predictions, index=X_future.index, columns=['Predicted_WQI'])
    predicted_daily_stats = df_prediction['Predicted_WQI'].resample('D').mean().reset_index()
    predicted_daily_stats.columns = ['날짜', 'WQI_평균']
    predicted_daily_stats['등급'] = predicted_daily_stats['WQI_평균'].apply(assign_wqi_grade)
    predicted_daily_stats['날짜'] = predicted_daily_stats['날짜'].dt.strftime('%Y-%m-%d')
    result_json = predicted_daily_stats.to_dict(orient='records')
    return jsonify(result_json)

@app.route('/predict_tci', methods=['GET'])
def get_tci_forecast():
    if lgbm_tci_model is None:
        return jsonify({"error": "TCI model is not initialized. Check if TCI data files are available."}), 500

    data_path = os.path.join(os.path.dirname(__file__))
    wqi_file_path = os.path.join(data_path, 'WQI_v3_final_result.csv')
    tci_files_path = os.path.join(data_path, '*관광기후지수.csv')

    df_hist_tci = pd.read_csv(wqi_file_path, index_col=0, parse_dates=True, encoding='utf-8')
    tci_files = glob.glob(tci_files_path)
    tci_df = pd.concat([pd.read_csv(f, encoding='utf-8') for f in tci_files], ignore_index=True)
    tci_df['tm'] = pd.to_datetime(tci_df['tm'])
    tci_df.set_index('tm', inplace=True)
    tci_df.sort_index(inplace=True)
    weather_cols = ['기온', '강수량', '풍속', '습도']
    agg_funs = {'기온': 'mean', '강수량': 'sum', '풍속': 'mean', '습도': 'mean'}
    weather_daily_df = df_hist_tci[weather_cols].resample('D').agg(agg_funs)
    weather_daily_df.columns = ['기온_평균', '강수량_합계', '풍속_평균', '습도_평균']
    merged_df = pd.merge(tci_df[['kmaTci']], weather_daily_df, left_index=True, right_index=True, how='inner')
    features_tci = ['기온_평균', '강수량_합계', '풍속_평균', '습도_평균', 'dayofweek', 'month', 'year', 'dayofyear'] + [f'tci_lag_{d}d' for d in [1, 2, 7]]

    start_date = (datetime.datetime.now() + datetime.timedelta(days=1)).strftime('%Y-%m-%d 00:00')
    forecast_hourly_dates = pd.date_range(start=start_date, periods=72, freq='h')
    기온=[24,24,24,23,23,23,23,23,23,23,24,25,26,26,28,28,28,28,27,27,25,25,24,24,24,24,23,23,23,23,23,23,23,23,24,25,27,27,27,28,28,27,26,26,24,22,21,21,20,19,19,19,18,18,18,18,18,20,22,23,25,26,27,28,29,28,27,26,24,22,22,21,20,20]
    예상강수량=[0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.5,0.5,0.8,0.5,0.0,0.0,0.0,1.7,2.1,2.2,6.5,6.6,5.7,5.9,9.8,9.1,0.8,0.8,0.5,0.8,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0]
    풍속=[1,1,1,1,1,2,2,2,2,2,2,3,3,4,3,4,4,3,3,3,3,3,3,3,3,1,3,2,1,1,0,1,1,1,0,1,1,2,2,2,2,1,0,1,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,2,1,1,2,1,0,1,1,1,1,3,2,2]
    습도=[90,90,90,90,90,95,90,95,95,95,90,90,85,85,80,75,75,70,75,75,80,85,90,90,90,90,90,95,95,95,95,90,95,90,85,75,65,55,55,50,50,55,60,65,75,80,85,85,90,90,95,95,95,95,95,95,95,85,80,70,55,50,45,45,45,45,50,60,70,75,80,80,80,85]
    future_weather_hourly = pd.DataFrame({'기온': 기온[:72], '강수량': 예상강수량[:72], '풍속': 풍속[:72], '습도': 습도[:72]}, index=forecast_hourly_dates)
    future_weather_daily = future_weather_hourly[weather_cols].resample('D').agg(agg_funs)
    future_weather_daily.columns = ['기온_평균', '강수량_합계', '풍속_평균', '습도_평균']
    X_future = future_weather_daily.copy()
    X_future['dayofweek'] = X_future.index.dayofweek
    X_future['month'] = X_future.index.month
    X_future['year'] = X_future.index.year
    X_future['dayofyear'] = X_future.index.dayofyear
    
    # lag 특징 생성 시, merged_df가 비어있지 않은지 확인
    if not merged_df.empty:
        history_tail = merged_df['kmaTci'].iloc[-10:]
        for d in [1, 2, 7]:
            if len(history_tail) >= d:
                X_future[f'tci_lag_{d}d'] = history_tail.iloc[-d]
            else: # 충분한 데이터가 없을 경우 0으로 채움
                X_future[f'tci_lag_{d}d'] = 0
    else: # merged_df가 비어있으면 lag 특징을 0으로 채움
        for d in [1, 2, 7]:
            X_future[f'tci_lag_{d}d'] = 0

    future_predictions = lgbm_tci_model.predict(X_future[features_tci])
    df_prediction = pd.DataFrame(future_predictions, index=X_future.index, columns=['TCI_예측값'])
    df_prediction['등급'] = df_prediction['TCI_예측값'].apply(assign_tci_grade)
    df_prediction.reset_index(inplace=True)
    df_prediction.rename(columns={'index': '날짜'}, inplace=True)
    df_prediction['날짜'] = df_prediction['날짜'].dt.strftime('%Y-%m-%d')
    result_json = df_prediction.to_dict(orient='records')
    return jsonify(result_json)

if __name__ == '__main__':
    initialize_models_and_thresholds()
    app.run(host='0.0.0.0', port=5000, debug=True)
