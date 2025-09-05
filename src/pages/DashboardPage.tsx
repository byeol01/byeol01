import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { useNavigate } from 'react-router-dom'; // useNavigate 임포트
import Navigation from '../components/Navigation';
import { StatusText, Description, getLevelText } from '../components/TourismIndex'; // TourismIndex에서 내보낸 컴포넌트 임포트
import TourismParameters from '../components/TourismParameters'; 
import TouristSpotSection from '../components/TouristSpotSection';
import WaterQualityIcon from '../components/Icons'; // 아이콘 컴포넌트 임포트

const PageContainer = styled.div`
  min-height: 100vh;
  background: #F2F4F8;
  padding: 80px 20px 20px 20px; /* 상단 패딩 추가 */
  font-family: 'Noto Sans KR', sans-serif;
`;

const ContentWrapper = styled.div`
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  margin-top: 20px;
`;

const MainContent = styled.div`
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px; /* 그리드 아이템 간격 추가 */
  margin-bottom: 30px;
  width: 100%;
`;

const LeftPanel = styled.div<{ $level?: number }>` // $level 타입을 일반 숫자로 변경
  background: rgba(255, 255, 255, 0.9);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(10px);
  width: 500px;
  height: 400px;
  display: flex; /* flex 컨테이너로 변경 */
  flex-direction: column; /* 세로 방향 정렬 */
  padding: 30px; /* 모든 방향 패딩 통일 */
  position: relative;
  
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: ${props => {
      switch (props.$level) {
        case 1: return 'rgba(0, 200, 81, 0.05)';
        case 2: return 'rgba(76, 175, 80, 0.05)';
        case 3: return 'rgba(255, 193, 7, 0.05)';
        case 4: return 'rgba(255, 152, 0, 0.05)';
        case 5: return 'rgba(244, 67, 54, 0.05)';
        default: return 'rgba(158, 158, 158, 0.05)';
      }
    }};
    border-radius: 20px;
    z-index: 0;
  }
  
  > * {
    position: relative;
    z-index: 1;
  }
`;

const RightPanel = styled.div`
  background: rgba(255, 255, 255, 0.9);
  border-radius: 20px;
  padding: 30px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(10px);
  width: 900px;
`;

const BottomContent = styled.div`
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
  margin-bottom: 30px;
  width: 100%;
`;

const NewsSection = styled.div`
  background: rgba(255, 255, 255, 0.9);
  border-radius: 20px;
  padding: 30px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(10px);
  width: 500px;
  
  .news-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
    
    h3 {
      margin: 0;
      color: #333;
      font-size: 1.2rem;
    }
    
    .more-btn {
      background: #007bff;
      color: white;
      border: none;
      padding: 8px 16px;
      border-radius: 20px;
      cursor: pointer;
      font-size: 0.9rem;
      transition: all 0.3s ease;
      
      &:hover {
        background: #0056b3;
        transform: translateY(-2px);
      }
    }
  }
  
  .news-list {
    .news-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 15px 0;
      border-bottom: 1px solid #f0f0f0;
      cursor: pointer;
      transition: all 0.3s ease;
      
      &:last-child {
        border-bottom: none;
      }
      
      &:hover {
        background: #f8f9fa;
        padding-left: 10px;
        border-radius: 10px;
      }
      
      .news-title {
        color: #333;
        font-weight: 500;
      }
      
      .news-arrow {
        color: #666;
        font-size: 18px;
      }
    }
  }
`;

const DateButtonContainer = styled.div`
  display: flex;
  gap: 10px;
  margin-top: 15px; /* 관광지수 텍스트 아래에 배치 */
  margin-bottom: 20px; /* 메인 콘텐츠와의 간격 */
  align-self: flex-start; /* LeftPanel의 왼쪽 정렬 */
`;

const DateButton = styled.button<{ $isActive: boolean }>`
  padding: 10px 20px;
  border-radius: 20px;
  border: 1px solid ${props => (props.$isActive ? '#007bff' : '#ccc')};
  background-color: ${props => (props.$isActive ? '#007bff' : '#fff')};
  color: ${props => (props.$isActive ? '#fff' : '#333')};
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.3s ease;

  &:hover {
    background-color: ${props => (props.$isActive ? '#0056b3' : '#f0f0f0')};
    color: ${props => (props.$isActive ? '#fff' : '#000')};
  }
`;

const TourismTitle = styled.h2` /* 관광지수 텍스트를 위한 새로운 styled component */
  font-size: 1.8rem;
  color: #333;
  font-weight: 600;
  margin: 0; /* 기본 margin 제거 */
  align-self: flex-start; /* LeftPanel의 왼쪽 정렬 */
`;

const MainContentCenter = styled.div` /* 아이콘과 설명을 중앙에 배치하기 위한 컨테이너 */
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1; /* 남은 공간을 채우도록 */
  padding-top: 0; /* 더 이상 필요 없음 */
`;

interface TourismData {
  comfort: string;
  climateTemp: number;
  waterQuality: string;
  level: number;
  status: string;
  description: string;
}

const DashboardPage: React.FC = () => {
  const [displayData, setDisplayData] = useState<TourismData | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>('tomorrow'); // 'tomorrow' or 'dayAfterTomorrow'
  const navigate = useNavigate();

  const [tourismData, setTourismData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // 등급을 점수(1-4)로 변환
  const gradeToScore = (grade: string): number => {
    switch (grade) {
      case '매우좋음': return 4;
      case '좋음': return 3;
      case '보통': return 2;
      case '나쁨': return 1;
      default: return 0;
    }
  };

  // 등급을 레벨(1-4, 매우좋음=1)로 변환
  const gradeToLevel = (grade: string): number => {
    switch (grade) {
      case '매우좋음': return 1;
      case '좋음': return 2;
      case '보통': return 3;
      case '나쁨': return 4;
      default: return 5; // 데이터 없음 또는 기타
    }
  };

  // 통합 점수를 최종 등급 문자열로 변환
  const scoreToGrade = (score: number): string => {
    if (score >= 3.5) return '매우좋음';
    if (score >= 2.5) return '좋음';
    if (score >= 1.5) return '보통';
    return '나쁨';
  };

  // 등급에 따른 설명 생성
  const getDescriptionForGrade = (grade: string): string => {
    switch (grade) {
      case '매우좋음': return '오늘은 춘천 관광하기에 매우 쾌적하고 \n물 관련 활동도 좋습니다.';
      case '좋음': return '대체로 관광하기 좋은 날씨입니다. \n즐거운 시간 보내세요.';
      case '보통': return '관광 활동에 큰 무리는 없지만, \n약간의 변수가 있을 수 있습니다.';
      case '나쁨': return '야외 활동 시 주의가 필요합니다. \n실내 관광지를 추천합니다.';
      default: return '예보 데이터를 확인 중입니다.';
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const [tciResponse, wqiResponse] = await Promise.all([
          fetch('http://127.0.0.1:5000/predict_tci'),
          fetch('http://127.0.0.1:5000/predict_wqi')
        ]);

        if (!tciResponse.ok || !wqiResponse.ok) {
          throw new Error('Network response was not ok');
        }

        const tciForecast = await tciResponse.json();
        const wqiForecast = await wqiResponse.json();

        const combinedData = tciForecast.map((tciDay: any) => {
          const wqiDay = wqiForecast.find((w: any) => w.날짜 === tciDay.날짜);
          if (wqiDay) {
            const tciScore = gradeToScore(tciDay.등급);
            const wqiScore = gradeToScore(wqiDay.등급);
            const combinedScore = (tciScore * 0.7) + (wqiScore * 0.3);
            const finalGrade = scoreToGrade(combinedScore);

            return {
              date: tciDay.날짜,
              tciGrade: tciDay.등급,
              wqiGrade: wqiDay.등급,
              combinedScore: combinedScore.toFixed(2),
              finalGrade: finalGrade,
            };
          }
          return null;
        }).filter(Boolean);

        setTourismData(combinedData);

      } catch (error) {
        console.error("데이터를 불러오는 데 실패했습니다.", error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  useEffect(() => {
    if (tourismData.length > 0) {
      const dataIndex = selectedDate === 'tomorrow' ? 0 : 1;
      const forecast = tourismData[dataIndex];

      if (forecast) {
        const finalGrade = forecast.finalGrade;
        const tciGrade = forecast.tciGrade;
        const wqiGrade = forecast.wqiGrade;

        const newDisplayData: TourismData = {
          comfort: tciGrade,
          climateTemp: 25, // 임시 기온 데이터
          waterQuality: wqiGrade,
          level: gradeToLevel(finalGrade),
          status: finalGrade,
          description: getDescriptionForGrade(finalGrade),
        };
        setDisplayData(newDisplayData);
      }
    }
  }, [tourismData, selectedDate]);

  const newsData = [
    {
      id: 1,
      title: "춘천시, 환경 보호 캠페인 시작",
    },
    {
      id: 2,
      title: "의암호 수질 개선 사업 추진",
    },
    {
      id: 3,
      title: "춘천 환경 사랑 시민 참여 유도",
    }
  ];

  const handleMoreNews = () => {
    navigate('/news'); // 춘천환경소식지 페이지로 이동
  };

  if (loading) {
    return (
      <PageContainer>
        <ContentWrapper>
          <p>예보 데이터를 불러오는 중입니다...</p>
        </ContentWrapper>
      </PageContainer>
    );
  }

  if (!displayData) {
    return (
      <PageContainer>
        <ContentWrapper>
          <p>예보 데이터를 표시할 수 없습니다. 백엔드 서버 상태를 확인해주세요.</p>
        </ContentWrapper>
      </PageContainer>
    );
  }

  return (
    <PageContainer>
      <ContentWrapper>
            <Navigation />

        <MainContent>
          <LeftPanel $level={displayData.level}>
            <TourismTitle>관광지수</TourismTitle> 
            <DateButtonContainer> 
              <DateButton $isActive={selectedDate === 'tomorrow'} onClick={() => setSelectedDate('tomorrow')}>내일</DateButton>
              <DateButton $isActive={selectedDate === 'dayAfterTomorrow'} onClick={() => setSelectedDate('dayAfterTomorrow')}>모레</DateButton>
            </DateButtonContainer>
            
            <MainContentCenter>
              <WaterQualityIcon level={displayData.level} size={100} />
              <StatusText $level={displayData.level}>
                {displayData.status}
              </StatusText>
              <Description>
                {displayData.description}
              </Description>
            </MainContentCenter>

          </LeftPanel>
          
          <RightPanel>
            <TourismParameters data={displayData} />
          </RightPanel>
        </MainContent>

        <BottomContent>
          <TouristSpotSection />
          <NewsSection>
            <div className="news-header">
              <h3>춘천환경소식지</h3>
              <button className="more-btn" onClick={handleMoreNews}>
                더보기
              </button>
            </div>
            <div className="news-list">
              {newsData.map((news) => (
                <div key={news.id} className="news-item">
                  <span className="news-title">{news.title}</span>
                  <span className="news-arrow">&gt;</span>
                </div>
              ))}
            </div>
          </NewsSection>
        </BottomContent>
      </ContentWrapper>
    </PageContainer>
  );
};

export default DashboardPage;
