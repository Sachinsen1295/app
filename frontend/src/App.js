import React, { useState } from 'react';
import './App.css';
import axios from 'axios';
import { Search, Calendar, MapPin, FileText, X, Loader2 } from 'lucide-react';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Badge } from './components/ui/badge';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchPerformed, setSearchPerformed] = useState(false);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedNews, setSelectedNews] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    try {
      const response = await axios.post(`${API}/search-news`, {
        query: query.trim()
      });
      
      setResults(response.data.results);
      setTotalCount(response.data.total_count);
      setSearchPerformed(true);
    } catch (error) {
      console.error('Search error:', error);
      setResults([]);
      setTotalCount(0);
    } finally {
      setLoading(false);
    }
  };

  const handleReadMore = async (newsId) => {
    setLoadingDetail(true);
    try {
      const response = await axios.get(`${API}/news/${newsId}`);
      setSelectedNews(response.data);
    } catch (error) {
      console.error('Error fetching news detail:', error);
    } finally {
      setLoadingDetail(false);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    try {
      return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
    } catch {
      return dateString;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <div className="bg-white border-b border-slate-200 shadow-sm">
        <div className="max-w-4xl mx-auto px-4 py-6">
          <div className="text-center">
            <h1 className="text-3xl font-bold text-slate-800 mb-2">News Search Assistant</h1>
            <p className="text-slate-600">Find news articles with intelligent keyword search</p>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-4xl mx-auto px-4 py-8">
        {/* Search Form */}
        <Card className="mb-8 shadow-lg border-0 bg-white/80 backdrop-blur-sm">
          <CardContent className="p-6">
            <form onSubmit={handleSearch} className="space-y-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-slate-400 h-5 w-5" />
                <Input
                  type="text"
                  placeholder="Search for news... (e.g., 'DLF court case', 'illegal construction')"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="pl-10 pr-4 py-3 text-lg border-slate-300 focus:border-blue-500 focus:ring-blue-500"
                />
              </div>
              <Button 
                type="submit" 
                disabled={loading || !query.trim()}
                className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg transition-colors"
              >
                {loading ? (
                  <>
                    <Loader2 className="animate-spin h-5 w-5 mr-2" />
                    Searching...
                  </>
                ) : (
                  <>
                    <Search className="h-5 w-5 mr-2" />
                    Search News
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Search Results */}
        {searchPerformed && (
          <div className="space-y-6">
            {/* Results Header */}
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-semibold text-slate-800">
                Search Results
                {totalCount > 0 && (
                  <span className="ml-2 text-sm font-normal text-slate-500">
                    ({totalCount} articles found)
                  </span>
                )}
              </h2>
            </div>

            {/* Results List */}
            {results.length > 0 ? (
              <div className="space-y-4">
                {results.map((news) => (
                  <Card key={news.id} className="shadow-md hover:shadow-lg transition-shadow border-0 bg-white/90 backdrop-blur-sm">
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between gap-4">
                        <CardTitle className="text-lg font-semibold text-slate-800 leading-tight">
                          {news.title}
                        </CardTitle>
                        <div className="flex items-center gap-2 text-sm text-slate-500 shrink-0">
                          <Calendar className="h-4 w-4" />
                          {formatDate(news.news_date)}
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent className="pt-0">
                      <div className="space-y-3">
                        {/* Metadata */}
                        <div className="flex items-center gap-4 text-sm">
                          {news.source && (
                            <div className="flex items-center gap-1 text-slate-600">
                              <FileText className="h-4 w-4" />
                              <span>{news.source}</span>
                            </div>
                          )}
                          {news.city && (
                            <div className="flex items-center gap-1 text-slate-600">
                              <MapPin className="h-4 w-4" />
                              <span>{news.city}</span>
                            </div>
                          )}
                          {news.type && (
                            <Badge variant="secondary" className="text-xs">
                              {news.type}
                            </Badge>
                          )}
                        </div>

                        {/* Description */}
                        <p className="text-slate-700 leading-relaxed">
                          {news.clean_description}
                        </p>

                        {/* Read More Button */}
                        <div className="pt-2">
                          <Dialog>
                            <DialogTrigger asChild>
                              <Button 
                                variant="outline" 
                                size="sm"
                                onClick={() => handleReadMore(news.id)}
                                className="text-blue-600 border-blue-200 hover:bg-blue-50 hover:border-blue-300"
                              >
                                Read Full Article
                              </Button>
                            </DialogTrigger>
                            <DialogContent className="max-w-4xl max-h-[80vh] overflow-hidden">
                              <DialogHeader>
                                <DialogTitle className="text-xl font-semibold text-slate-800 pr-8">
                                  {selectedNews?.title || 'Loading...'}
                                </DialogTitle>
                              </DialogHeader>
                              
                              {loadingDetail ? (
                                <div className="flex items-center justify-center py-8">
                                  <Loader2 className="animate-spin h-8 w-8 text-blue-600" />
                                </div>
                              ) : selectedNews ? (
                                <div className="space-y-4 overflow-y-auto max-h-[60vh] pr-2">
                                  {/* Article Metadata */}
                                  <div className="flex items-center gap-4 text-sm text-slate-600 pb-3 border-b">
                                    <div className="flex items-center gap-1">
                                      <Calendar className="h-4 w-4" />
                                      {formatDate(selectedNews.news_date)}
                                    </div>
                                    {selectedNews.source && (
                                      <div className="flex items-center gap-1">
                                        <FileText className="h-4 w-4" />
                                        {selectedNews.source}
                                      </div>
                                    )}
                                    {selectedNews.city && (
                                      <div className="flex items-center gap-1">
                                        <MapPin className="h-4 w-4" />
                                        {selectedNews.city}
                                      </div>
                                    )}
                                    {selectedNews.type && (
                                      <Badge variant="secondary">
                                        {selectedNews.type}
                                      </Badge>
                                    )}
                                  </div>
                                  
                                  {/* Article Content */}
                                  <div className="prose prose-slate max-w-none">
                                    <div className="text-slate-700 leading-relaxed whitespace-pre-wrap">
                                      {selectedNews.clean_description}
                                    </div>
                                  </div>
                                </div>
                              ) : null}
                            </DialogContent>
                          </Dialog>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card className="shadow-md border-0 bg-white/90 backdrop-blur-sm">
                <CardContent className="text-center py-12">
                  <div className="text-slate-500">
                    <Search className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p className="text-lg font-medium mb-2">No articles found</p>
                    <p className="text-sm">Try different keywords or check your search terms</p>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )}

        {/* Welcome Message */}
        {!searchPerformed && (
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardContent className="text-center py-12">
              <div className="text-slate-600">
                <Search className="h-16 w-16 mx-auto mb-6 text-blue-500 opacity-60" />
                <h2 className="text-2xl font-semibold mb-4 text-slate-800">Welcome to News Search</h2>
                <p className="text-lg mb-4">
                  Search through news articles using intelligent keyword matching
                </p>
                <div className="text-sm space-y-2 max-w-md mx-auto">
                  <p><strong>Try searching for:</strong></p>
                  <div className="flex flex-wrap gap-2 justify-center">
                    <Badge variant="outline">DLF court case</Badge>
                    <Badge variant="outline">illegal construction</Badge>
                    <Badge variant="outline">property dispute</Badge>
                    <Badge variant="outline">government policy</Badge>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

export default App;