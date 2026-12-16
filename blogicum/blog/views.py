from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

PAGE_SIZE = 10
User = get_user_model()


def public_filter():
    """Select only posts visible to all visitors."""
    return Q(is_published=True, category__is_published=True,
             pub_date__lte=timezone.now())


def post_queryset():
    """Fetch related display fields and counts in the same query."""
    return Post.objects.select_related(
        'author', 'category', 'location',
    ).annotate(comment_count=Count('comments')).order_by('-pub_date', '-pk')


def rendered_page(request, template, posts, **context):
    """Paginate a list of posts and render it."""
    context['page_obj'] = Paginator(posts, PAGE_SIZE).get_page(
        request.GET.get('page'),
    )
    return render(request, template, context)


def accessible_post(request, post_id):
    """Find a public post or a private post owned by this visitor."""
    condition = public_filter()
    if request.user.is_authenticated:
        condition |= Q(author=request.user)
    return get_object_or_404(post_queryset().filter(condition), pk=post_id)


def index(request):
    """Show the latest public posts."""
    return rendered_page(
        request, 'blog/index.html', post_queryset().filter(public_filter()),
    )


def category_posts(request, category_slug):
    """Display public entries in a published category."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = post_queryset().filter(public_filter(), category=category)
    return rendered_page(request, 'blog/category.html', posts,
                         category=category)


def profile(request, username):
    """Display public posts, or all posts to the profile owner."""
    author = get_object_or_404(User, username=username)
    posts = post_queryset().filter(author=author)
    if request.user != author:
        posts = posts.filter(public_filter())
    return rendered_page(request, 'blog/profile.html', posts, profile=author)


@login_required
def edit_profile(request):
    """Allow a user to change only their own profile."""
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        instance=request.user,
    )
    if form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


def post_detail(request, post_id):
    """Display the post and its comments."""
    return render_detail(request, accessible_post(request, post_id),
                         CommentForm())


def render_detail(request, post, form):
    """Render a post and ordered comments with the supplied form."""
    return render(request, 'blog/detail.html', {
        'post': post, 'form': form,
        'comments': post.comments.select_related('author'),
    })


@login_required
def create_post(request):
    """Create a post for the authenticated account."""
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
    )
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """Update a post belonging to the authenticated account."""
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None, instance=post,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Confirm and delete the user's own post."""
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post), 'post': post,
    })


@login_required
@require_POST
def add_comment(request, post_id):
    """Add a comment to an accessible post."""
    post = accessible_post(request, post_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return render_detail(request, post, form)
    comment = form.save(commit=False)
    comment.author = request.user
    comment.post = post
    comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    """Allow an author to edit a comment on its actual post."""
    accessible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = CommentForm(
        request.POST if request.method == 'POST' else None, instance=comment,
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'form': form, 'comment': comment,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Confirm and remove a comment belonging to its author."""
    accessible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
