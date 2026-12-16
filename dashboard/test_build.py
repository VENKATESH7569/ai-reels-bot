import os, unittest
from unittest.mock import patch,Mock
import build

class PublicReport(unittest.TestCase):
    def test_older_report_cannot_reset_daily_insights(self):
        row={}
        build.merge_insights(row,[102,7,0],{'cache_age':{'instagram':60}})
        build.merge_insights(row,[4,3,0],{'cache_age':{'instagram':1800}})
        self.assertEqual(row['instagram'],[102,7,0])
        self.assertEqual(row['igSnapshot']['instagram0']['at'],(build.now-build.timedelta(seconds=60)).isoformat())

    def test_new_receipt_before_rolling_report_and_partial_likes(self):
        row=dict(platforms=['youtube','instagram'],date=build.stamp,igMediaId='12345678901234567')
        client=Mock(account='owner')
        item=dict(media_id=row['igMediaId'],media_permalink='https://www.instagram.com/reel/example/',
                  media_views=4,media_like_count=None)
        client.tool.return_value=dict(status='done',data=[dict(item,media_id='other',media_views=900),item])
        build.recent_reels([row],client)
        self.assertEqual(row['ig'],'example')
        self.assertEqual(row['instagram'],[4,None,None])
        self.assertTrue(build.missing_recent([row]))
        item.update(media_views=None,media_like_count=0)
        build.recent_reels([row],client)
        self.assertEqual(row['instagram'],[4,0,None])
        self.assertFalse(build.missing_recent([row]))
        self.assertEqual(client.tool.call_args.args,('get_data',))
        self.assertEqual(client.tool.call_args.kwargs['date_from'],str(build.now.astimezone(build.IST).date()))

    @patch.dict(os.environ, {'WINDSOR_API_KEY':'test'})
    def test_repeat_titles_and_cached_zero(self):
        rows=[dict(title='Same',igMediaId=i) for i in ('1','2')]
        response={'cache_age':{'instagram':3600},'data':[
            dict(media_id='1',media_shortcode='a',media_views=20,media_like_count=0),
            dict(media_id='2',media_shortcode='b',media_views=54,media_like_count=7)]}
        with patch.object(build,'get',return_value=response):
            build.windsor(rows,'instagram',{'Same':'2'})
        self.assertEqual([r['instagram'][:2] for r in rows],[[20,0],[54,7]])
        self.assertEqual(rows[0]['igCachedAt'],build.now.timestamp()-3600)

    def test_missing_script_prevents_deployment(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            site=Path(directory)
            (site/'index.html').write_text('<script defer src="./preview.js?v=6"></script>')
            with self.assertRaisesRegex(RuntimeError, 'preview.js'):
                build.validate_site(site)
            (site/'preview.js').write_text('function previewDetails(){}')
            build.validate_site(site)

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
