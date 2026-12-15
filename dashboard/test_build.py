import os, unittest
from unittest.mock import patch
import build

class PublicReport(unittest.TestCase):
    @patch.dict(os.environ, {'WINDSOR_API_KEY':'test'})
    def test_match(self):
        row={'title':'Test','yt':'testvideo'}
        with patch.object(build,'get',return_value={'data':[
            {'media_id':'33','media_shortcode':'mycode','media_views':167,'media_like_count':12},
            {'media_id':'different','media_shortcode':'quota message','media_views':0}]}):
            build.windsor([row],'instagram',{'Test':'33'})
        self.assertEqual(row['ig'],'mycode')
        self.assertEqual(row['instagram'],[167,12,None])
        self.assertFalse(build.needs(row,'instagram'))
        with patch.object(build,'get',return_value={'data':[{'video':'testvideo','video_view_count':42,'video_like_count':0}]}):
            build.windsor([row],'youtube',{})
        self.assertEqual(row['youtube'],[42,0,None])
        self.assertFalse(build.needs(row,'youtube'))

    @patch.dict(os.environ, {'WINDSOR_API_KEY':'test','YT_DATA_API_KEY':'read-only'})
    def test_free_split(self):
        row={'title':'Test','yt':'testvideo'}
        video={'id':'testvideo','status':{'privacyStatus':'public'},'statistics':{'viewCount':'103','likeCount':'17'}}
        with patch.object(build,'get',return_value={'items':[video]}) as request:
            build.youtube([row])
            build.windsor([row],'youtube',{})
            self.assertEqual(request.call_count,1)
            self.assertEqual(row['youtube'],[103,17,None])
            self.assertEqual(row['sources']['youtube0'],'YouTube')

    def test_partial_data(self):
        row={'instagram':[103,9,3],'updated':{'instagram0':'old'}}
        build.fill(row,'instagram',[None,14,4],'Instagram')
        self.assertEqual(row['instagram'],[103,14,4])
        self.assertEqual(row['updated']['instagram0'],'old')
        self.assertEqual(row['sources']['instagram1'],'Instagram')
        self.assertTrue(build.needs(row,'instagram'))
        build.fill(row,'instagram',[206,10,2],'Windsor.ai')
        self.assertEqual(row['instagram'],[206,14,4])

if __name__=='__main__':unittest.main()
